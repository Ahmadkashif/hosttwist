"""Where does an installed Chrome differ from the standard's rules? Reads data/chrome-*.json."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from hosttwist.compare import compare, kind

for name in sys.argv[1:]:
    cs = json.loads(Path(f"data/chrome-{name}.json").read_text())
    how, real, same_kind, found, alarm, shown = Counter(), 0, 0, 0, 0, []
    for c in cs:
        t = compare(c["input"], c.get("base"))
        h = None if c.get("failure") else c["hostname"]
        k = kind(h, t.python)
        same_kind += k == t.kind
        real += k != "same"
        found += k != "same" and t.twisted
        alarm += k == "same" and t.twisted
        if h != t.browser:
            how["standard refuses, Chrome accepts" if t.browser is None else "standard accepts, Chrome refuses" if h is None else "another host"] += 1
            if h is not None:
                shown.append((c["input"], c.get("base"), t.browser, h))
    print(name, len(cs), "same host as Chrome:", len(cs) - sum(how.values()), dict(how), "twisted in Chrome", real, "found", found, "false alarms", alarm)
    if name != "l1":
        web = [s for s in shown if re.match(r"\s*(https?|wss?|ftp):", s[0], re.I) or s[1] and s[1].startswith("http")]
        print("   another host, web schemes:", len([s for s in web if s[2]]), [s for s in web if s[2]][:8])
        print("   accepted, web schemes:", len([s for s in web if s[2] is None]), Counter("space" if " " in s[3] or "%20" in s[3] else "other" for s in web if s[2] is None), [s for s in web if s[2] is None and "%20" not in s[3]][:8])
        print("   other schemes:", Counter(re.match(r"\s*([a-z.+-]*)", s[0], re.I)[1].lower() for s in shown if s not in web).most_common(12))
