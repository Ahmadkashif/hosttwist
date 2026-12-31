"""How well are the twisted addresses found? `twists.py design|test|fuzz|links`, -v to list."""
import ipaddress
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

from hosttwist.compare import compare, kind, python_host

ODD = re.compile(r"[\\%\x00-\x20\x7f-\U0010ffff\[\]]|^(?![A-Za-z][A-Za-z0-9+.-]*://[^/])|://[^/?#]*@|://(?:[0-9]+|0[xX][0-9a-fA-F]*)(?:[.:/?#]|$)")
STRICT = re.compile(r"(?:https?|ftp|wss?)://(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}\.?(?::[0-9]{1,5})?(?:[/?#][!-~]*)?", re.I)


def odd(url, base):
    """Simple method 1: any sign that lists of tricky addresses warn about."""
    return bool(ODD.search(url))


def strict(url, base):
    """Simple method 2: anything that is not a plain name.name address."""
    return not STRICT.fullmatch(url)


def clean(url, base):
    """Simple method 3: tidy the address the usual ways, then ask Python again."""
    before = python(url, base)
    tidy = url.strip().replace("\\", "/")
    tidy = re.sub(r"^([a-z][a-z0-9+.-]*):/*(?=[^/])", r"\1://", tidy, flags=re.I)
    after = python(tidy, base)
    if after is None:
        return before is not None
    name = unquote(after)
    try:
        name = name.encode("idna").decode().lower()
    except UnicodeError:
        return bool(before)
    if name and not re.fullmatch(r"[!-~]+", name):
        return True
    try:
        name = str(ipaddress.ip_address(name))
    except ValueError:
        if re.search(r"(?:^|\.)(?:[0-9]+|0x[0-9a-f]*)\.?$", name):
            return True
    return name != before


def python(url, base):
    try:
        return python_host(url, base)
    except ValueError:
        return None


part = sys.argv[1]
cases = json.loads(Path(f"data/{part}.json").read_text())
truth, kinds, table, right = [], Counter(), {}, 0
for c in cases:
    b = None if c.get("failure") else c["hostname"]
    k = kind(b, python(c["input"], c.get("base")))
    t = compare(c["input"], c.get("base"))
    kinds[k] += 1
    right += t.browser == b
    for name, said in (("hosttwist", t.twisted), ("odd signs", odd(c["input"], None)), ("strict pattern", strict(c["input"], None)), ("tidy and ask again", clean(c["input"], c.get("base")))):
        a = table.setdefault(name, [0, 0, 0, 0])
        a[(0 if said else 1) if k != "same" else (2 if said else 3)] += 1
    if "-v" in sys.argv and k in ("other host", "only browser", "other spelling"):
        print(f"{k:15} {c['input']!r:50} base={c.get('base')} browser={b!r} python={t.python!r} {[w[:60] for w in t.why]}")
out = {"cases": len(cases), "browser reading right": right, "kinds": dict(kinds), "found, missed, false alarm, rightly quiet": table}
Path(f"study/{part}.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
