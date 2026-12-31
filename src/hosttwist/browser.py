"""Which host does a browser go to? The parsing steps of the URL Standard (https://url.spec.whatwg.org/),
as far as they decide the scheme, the host, and if the address is refused. Paths are not kept."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

import idna

SPECIAL = {"http", "https", "ws", "wss", "ftp", "file"}
TRIM = "".join(map(chr, range(0x21)))
FORBIDDEN = set("\0\t\n\r #/:<>?@[\\]^|")
FORBIDDEN_DOMAIN = FORBIDDEN | set(map(chr, range(0x20))) | {"%", "\x7f"}
DRIVE = re.compile(r"[A-Za-z][:|]\Z")


class Refused(ValueError):
    """The browser gives an error for this address."""


@dataclass
class Read:
    scheme: str
    host: str | None  # None: this kind of address has no host at all
    opaque: bool = False  # a path such as mailto:someone, nothing can be joined to it
    notes: list[str] = field(default_factory=list)


def number(s: str) -> int:
    if not s:
        raise Refused("an empty part in an IPv4 address")
    base = 10
    if s[:2] in ("0x", "0X"):
        s, base = s[2:], 16
    elif len(s) > 1 and s[0] == "0":
        s, base = s[1:], 8
    if not s:
        return 0
    if not re.fullmatch({10: "[0-9]+", 8: "[0-7]+", 16: "[0-9a-fA-F]+"}[base], s):
        raise Refused("the last part is a number, so it must be an IPv4 address, and it is not a valid one")
    return int(s, base) if len(s) < 4000 else 1 << 64


def ends_in_number(host: str) -> bool:
    parts = host.split(".")
    if parts[-1] == "":
        parts.pop()
    last = parts[-1] if parts else ""
    return bool(re.fullmatch(r"[0-9]+|0[xX][0-9a-fA-F]*", last))


def ipv4(host: str) -> str:
    parts = host.split(".")
    if parts[-1] == "" and len(parts) > 1:
        parts.pop()
    if len(parts) > 4:
        raise Refused("an IPv4 address has at most four parts")
    n = [number(p) for p in parts]
    if any(x > 255 for x in n[:-1]) or n[-1] >= 256 ** (5 - len(n)):
        raise Refused("a number in the IPv4 address is too large")
    value = n[-1] + sum(x * 256 ** (3 - i) for i, x in enumerate(n[:-1]))
    return ".".join(str(value >> s & 255) for s in (24, 16, 8, 0))


def ipv6(s: str) -> str:
    bad = Refused("not a valid IPv6 address")
    if s.count("::") > 1 or ":::" in s or not re.fullmatch(r"[0-9a-fA-F:.]+", s):
        raise bad

    def pieces(t: str, last: bool) -> list[int]:
        out: list[int] = []
        if not t:
            return out
        parts = t.split(":")
        for i, p in enumerate(parts):
            if "." in p:
                q = p.split(".")
                if not (last and i == len(parts) - 1 and len(q) == 4 and all(re.fullmatch(r"0|[1-9][0-9]{0,2}", x) and int(x) < 256 for x in q)):
                    raise bad
                out += [int(q[0]) * 256 + int(q[1]), int(q[2]) * 256 + int(q[3])]
            elif re.fullmatch(r"[0-9a-fA-F]{1,4}", p):
                out.append(int(p, 16))
            else:
                raise bad
        return out

    head, gap, tail = s.partition("::")
    a, b = pieces(head, not gap), pieces(tail, True)
    if len(a) + len(b) > 7 if gap else len(a) != 8:
        raise bad
    n = a + [0] * (8 - len(a) - len(b)) + b
    best = (1, -1)  # the longest run of zeros, the first one if two are equal
    i = 0
    while i < 8:
        j = i
        while j < 8 and n[j] == 0:
            j += 1
        if j - i > best[0]:
            best = (j - i, i)
        i = max(j, i + 1)
    size, at = best
    if at < 0:
        return ":".join(f"{x:x}" for x in n)
    return ":".join(f"{x:x}" for x in n[:at]) + "::" + ":".join(f"{x:x}" for x in n[at + size:])


def to_ascii(domain: str) -> str:
    """Unicode ToASCII with the options that the URL Standard asks for."""
    try:
        mapped = idna.uts46_remap(domain, std3_rules=False, transitional=False)
    except idna.IDNAError:
        raise Refused("a character that is not allowed in a host") from None
    labels = mapped.split(".")
    plain = []
    for x in labels:
        if x.startswith("xn--"):
            try:
                u = x[4:].encode("ascii").decode("punycode")
            except UnicodeError:
                raise Refused("a broken xn-- name") from None
            if not u or u.isascii():
                raise Refused("a broken xn-- name")
            try:
                same = idna.uts46_remap(u, std3_rules=False, transitional=False) == u
            except idna.IDNAError:
                same = False
            if not same or "." in u or u.encode("punycode").decode() != x[4:]:
                raise Refused("a broken xn-- name")
            x = u
        plain.append(x)
    for x in plain:
        if x and unicodedata.category(x[0]).startswith("M"):
            raise Refused("a name that starts with a combining mark")
        for i, c in enumerate(x):
            if c in "\u200c\u200d":
                try:
                    ok = idna.valid_contextj(x, i)
                except ValueError:
                    ok = False
                if not ok:
                    raise Refused("an invisible joiner in the wrong place")
    if any(unicodedata.bidirectional(c) in ("R", "AL", "AN") for x in plain for c in x):
        for x in plain:
            try:
                if x:
                    idna.check_bidi("".join(c if unicodedata.bidirectional(c) else "a" for c in x), check_ltr=True)  # characters without a direction count as left to right
            except idna.IDNAError:
                raise Refused("right-to-left and left-to-right letters are mixed in one name") from None
    return ".".join(x if x.isascii() else "xn--" + x.encode("punycode").decode() for x in plain)


def unescape(s: str) -> str:
    raw = re.sub(rb"%([0-9a-fA-F]{2})", lambda m: bytes([int(m[1], 16)]), s.encode("utf-8", "surrogatepass"))
    return raw.decode("utf-8", "replace")


def host(text: str, special: bool = True, notes: list[str] | None = None) -> str:
    notes = [] if notes is None else notes
    if text.startswith("["):
        if not text.endswith("]") or len(text) < 2:
            raise Refused("a square bracket is not closed")
        out = "[" + ipv6(text[1:-1]) + "]"
        if out != text.lower():
            notes.append("ipv6")
        return out
    if not special:
        if set(text) & FORBIDDEN:
            raise Refused("a character that is not allowed in a host")
        out = "".join(c if " " <= c < "\x7f" else "".join(f"%{b:02X}" for b in c.encode("utf-8", "replace")) for c in text)
        if out != text:
            notes.append("escape")
        return out
    domain = unescape(text)
    if domain != text:
        notes.append("percent")
    domain = "".join("\ufffd" if "\ud800" <= c <= "\udfff" else c for c in domain)
    if domain.isascii():
        out = domain.lower()
    else:
        out = to_ascii(domain)
        notes.append("mapped" if "xn--" not in out else "international")
    if not out:
        raise Refused("nothing is left of the host")
    if set(out) & FORBIDDEN_DOMAIN:
        raise Refused("a character that is not allowed in a host")
    if ends_in_number(out):
        ip = ipv4(out)
        if ip != out:
            notes.append("number")
        return ip
    return out


def authority(rest: str, scheme: str, notes: list[str]) -> str:
    """The host from the text after the slashes."""
    special = scheme in SPECIAL
    m = re.search(r"[/?#\\]" if special else r"[/?#]", rest)
    if m:
        if m[0] == "\\":
            notes.append("backslash")
        rest = rest[:m.start()]
    login, at, place = rest.rpartition("@")
    if at:
        notes.append("login")
        if not place:
            raise Refused("there is a login but no host")
    # the first colon outside square brackets starts the port
    inside, cut = False, None
    for i, c in enumerate(place):
        if c == "[":
            inside = True
        elif c == "]":
            inside = False
        elif c == ":" and not inside:
            cut = i
            break
    name, port = (place, "") if cut is None else (place[:cut], place[cut + 1:])
    if not name and (special or cut is not None):
        raise Refused("the host is missing")
    out = host(name, special, notes) if name else ""
    if port and not re.fullmatch("[0-9]+", port):
        raise Refused("the port is not a number")
    if len(port.lstrip("0")) > 5 or int(port or 0) > 65535:
        raise Refused("the port is too large")
    return out


def file_host(rest: str, base: Read | None, notes: list[str]) -> str:
    if not re.match(r"[/\\]", rest):
        return base.host or "" if base and base.scheme == "file" else ""
    if not re.match(r"[/\\]{2}", rest):
        return base.host or "" if base and base.scheme == "file" else ""
    if "\\" in rest[:2]:
        notes.append("backslash")
    name = re.split(r"[/\\?#]", rest[2:], maxsplit=1)[0]
    if DRIVE.match(name):
        notes.append("drive")
        return ""
    if not name:
        return ""
    out = host(name, True, notes)
    if out == "localhost":
        notes.append("localhost")
        return ""
    return out


def read(url: str, base: str | Read | None = None) -> Read:
    """Read an address as a browser does. Raises Refused when the browser would."""
    if isinstance(base, str):
        base = read(base)
    notes: list[str] = []
    text = url.lstrip(TRIM)
    if text.rstrip(TRIM) != text:
        notes.append("trailing")
    text = re.sub(r"[\t\n\r]", "", text.rstrip(TRIM))
    m = re.match(r"([A-Za-z][A-Za-z0-9+.\-]*):", text)
    if not m:
        if base is None:
            raise Refused("it does not start with a scheme such as https:")
        if base.opaque:
            if text.startswith("#"):
                return Read(base.scheme, base.host, True, notes)
            raise Refused("nothing can be joined to this kind of base address")
        scheme, rest, relative = base.scheme, text, True
    else:
        scheme, rest = m[1].lower(), text[m.end():]
        relative = base is not None and base.scheme == scheme and scheme in SPECIAL and not rest.startswith("//")
    if scheme == "file":
        return Read(scheme, file_host(rest, base, notes), False, notes)
    special = scheme in SPECIAL
    if relative:
        start = re.match(r"[/\\]{2}" if special else "//", rest)
        # after "http:" only two real slashes start a host; "/\" does so as well, one step later
        if not start:
            if m:
                notes.append("noslash")
            if not special:
                notes.append("unknown")
            return Read(scheme, base.host, False, notes)
    elif not special:
        if rest.startswith("//"):
            return Read(scheme, authority(rest[2:], scheme, notes), False, notes)
        return Read(scheme, None, not rest.startswith("/"), notes)
    if special:
        slashes = re.match(r"[/\\]*", rest)[0]
        if "\\" in slashes:
            notes.append("backslash")
        if len(slashes) != 2:
            notes.append("slashes")
        return Read(scheme, authority(rest[len(slashes):], scheme, notes), False, notes)
    return Read(scheme, authority(rest[2:], scheme, notes), False, notes)
