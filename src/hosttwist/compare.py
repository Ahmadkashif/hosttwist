"""Put the browser's reading next to Python's."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from urllib.parse import urljoin, urlsplit

from .browser import Refused, host, read

KINDS = {
    "same": "both read the same host",
    "other host": "both accept it, and they read different hosts",
    "other spelling": "the same host in another spelling, so comparing text goes wrong",
    "only browser": "a browser opens it, Python sees no host or stops",
    "only python": "Python accepts it, a browser refuses it",
}
WHY = {
    "backslash": "A browser treats \\ like /. Python treats it as an ordinary letter.",
    "slashes": "A browser does not mind too few or too many slashes after the scheme. Python needs exactly two.",
    "noslash": "With a base address, a browser takes this as a path on the base's own host.",
    "percent": "A browser turns codes such as %61 back into letters inside the host. Python leaves them.",
    "mapped": "A browser changes look-alike characters, such as full-width letters, into plain ones. Python keeps them.",
    "international": "A browser turns international names into their xn-- form. Python keeps the letters.",
    "number": "A browser reads this number as an IPv4 address. Python keeps the text.",
    "ipv6": "A browser writes the IPv6 address in its short form. Python keeps the text.",
    "escape": "For a scheme it does not know, a browser writes other letters in the host as % codes. Python keeps them.",
    "unknown": "Python does not join a short address to a base whose scheme it does not know. A browser does.",
    "trailing": "A browser cuts spaces at the end. Python keeps them.",
    "localhost": "For file: addresses a browser drops the host \"localhost\".",
    "drive": "A browser reads this as a Windows drive, not as a host.",
}


@dataclass
class Twist:
    url: str
    kind: str
    browser: str | None  # None when refused
    python: str | None
    why: list[str]

    @property
    def twisted(self) -> bool:
        return self.kind != "same"

    def json(self) -> dict:
        return asdict(self)


def python_host(url: str, base: str | None = None) -> str:
    """What urllib.parse gives. Raises ValueError when it stops."""
    parts = urlsplit(urljoin(base, url) if base else url)
    parts.port  # a wrong port is only noticed here
    return parts.hostname or ""


def bare(h: str) -> str:
    """Python leaves out the square brackets of an IPv6 address. That is no difference."""
    return h[1:-1] if h.startswith("[") and h.endswith("]") else h


def same_place(browser: str, python: str) -> bool:
    """Would a browser take Python's text to the same host?"""
    for t in (python, f"[{python}]"):
        try:
            if host(t) == browser:
                return True
        except (Refused, ValueError):
            pass
    try:  # a scheme that browsers do not know: letters may stand as % codes
        return host(python, special=False).lower() == browser.lower()
    except (Refused, ValueError):
        return False


def kind(browser: str | None, python: str | None) -> str:
    if browser is None and python is None:
        return "same"
    if browser is None:
        return "only python" if python else "same"  # no host on either side: nothing to go to
    if bare(browser) == (python or ""):
        return "same"
    if not python:
        return "only browser"
    if browser and same_place(browser, python):
        return "other spelling"
    return "other host"


def compare(url: str, base: str | None = None) -> Twist:
    why: list[str] = []
    try:
        r = read(url, base)
        b, notes = r.host or "", r.notes
    except Refused as e:
        b, notes = None, []
        why.append(f"A browser refuses it: {e}.")
    try:
        p, stop = python_host(url, base), ""
    except ValueError as e:
        p, stop = None, str(e)
    k = kind(b, p)
    if k == "same":
        return Twist(url, k, b, p, [])
    why += [WHY[n] for n in dict.fromkeys(notes) if n in WHY]
    if stop:
        why.append(f"Python stops: {stop.rstrip('.')}.")
    if not why:
        why.append("The two sets of rules split this address in different places.")
    return Twist(url, k, b, p, why)
