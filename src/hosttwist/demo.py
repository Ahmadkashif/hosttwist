"""Run the bundled Web Platform Tests cases live and write the page."""
from __future__ import annotations

import json
import platform
import time
from collections import Counter
from importlib import resources
from pathlib import Path

from .compare import compare

SITE = "https://good.example/login"
EXAMPLES = [
    ("https://evil.example\\@good.example/", None),
    ("/\\evil.example", SITE),
    ("///evil.example", SITE),
    ("https:evil.example/", None),
    ("http://2130706433/", None),
    ("http://ev%69l.example/", None),
    ("http://ｅｖｉｌ.example/", None),
    ("http://127.0.0.256/", None),
    ("https://good.example/path@evil.example", None),
]


def cases() -> list[dict]:
    return [c for c in json.loads((resources.files("hosttwist.bundled") / "urltestdata.json").read_text()) if isinstance(c, dict)]


def score() -> tuple[int, int, Counter]:
    kinds, right, all_ = Counter(), 0, cases()
    for c in all_:
        t = compare(c["input"], c.get("base"))
        right += t.browser == (None if c.get("failure") else c["hostname"])
        kinds[t.kind] += 1
    return right, len(all_), kinds


def write(out: Path) -> None:
    t0 = time.time()
    right, n, kinds = score()
    took = time.time() - t0
    shown = [compare(u, b).json() | {"base": b} for u, b in EXAMPLES]
    for t in shown:
        print(f"  {t['kind']:15} {t['url']}")
    print(f"\nWeb Platform Tests, run now in {took:.1f} s: the browser's host is right in {right} of {n} cases.")
    print("Next to Python " + platform.python_version() + ": " + ", ".join(f"{v} {k}" for k, v in kinds.most_common()))
    res = json.loads((resources.files("hosttwist.bundled") / "results.json").read_text())
    f, l = res["fuzz"], res["links"]
    print(f"Recorded on {res['measured']}: {f['found']['hosttwist'][0]:,} of {f['twisted']:,} twisted addresses found among {f['n']:,} random ones, {f['found']['hosttwist'][1]} false alarms; {l['n']:,} ordinary links, no alarm.")
    page = (resources.files("hosttwist.bundled") / "page.html").read_text()
    data = json.dumps({"examples": shown, "kinds": kinds, "right": right, "n": n, "results": res}, separators=(",", ":")).replace("</", "<\\/")
    page = page.replace("{{PYTHON}}", platform.python_version()).replace("{{DATE}}", res["measured"]).replace("{{NODE}}", res["node"]).replace("{{DATA}}", data)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print("Page:", out)
