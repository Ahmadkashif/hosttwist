"""Score on the Web Platform Tests. `study.py design` or `study.py test`, with -v for the misses."""
import json
import sys
from pathlib import Path

from hosttwist.browser import Refused, host, read
from hosttwist.compare import kind, python_host

part = sys.argv[1]
cases = json.loads(Path(f"data/{part}.json").read_text())
right, miss = 0, []
for c in cases:
    want = None if c.get("failure") else (c["protocol"], c["hostname"])
    try:
        r = read(c["input"], c.get("base"))
        got = (r.scheme + ":", r.host or "")
    except Refused as e:
        got = None
    if got == want:
        right += 1
    else:
        miss.append((c["input"], c.get("base"), "want", want, "got", got))
print(part, "browser rules right", right, "of", len(cases))
if "-v" in sys.argv:
    for m in miss[:60]:
        print("  ", m)
for name in ("toascii.json", "IdnaTestV2.json"):
    n = ok = 0
    out = []
    for i, c in enumerate(json.loads(Path("data/wpt", name).read_text())):
        if not isinstance(c, dict) or (i % 2 == 0) != (part == "design"):
            continue
        n += 1
        try:
            got = host(c["input"]) if c["input"] else None
        except Refused:
            got = None
        ok += got == c["output"]
        if got != c["output"]:
            out.append((c["input"], c["output"], got))
    print(part, name, ok, "of", n)
    if "-v" in sys.argv:
        for m in out[:25]:
            print("  ", m)
