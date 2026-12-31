from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .compare import KINDS, Twist, compare


def plain(s: str | None, none: str = "refused") -> str:
    """Text that is safe to print: hidden characters are shown as codes."""
    if s is None:
        return none
    if s == "":
        return "(no host)"
    return "".join(c if c.isprintable() else c.encode("unicode_escape", "backslashreplace").decode() for c in s)


def show(t: Twist, place: str = "") -> None:
    print(f"{place}{plain(t.url)}\n    {t.kind}: {KINDS[t.kind]}\n    browser  {plain(t.browser)}\n    Python   {plain(t.python, 'stops with an error')}")
    for w in t.why:
        print("    - " + plain(w))


def main() -> None:
    ap = argparse.ArgumentParser(prog="hosttwist", description="Finds web addresses that a browser and Python's urllib.parse read as different hosts.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="look at one address")
    c.add_argument("url")
    s = sub.add_parser("scan", help="look at a file with one address on each line, and show only the twisted ones")
    s.add_argument("file", help="or - for standard input")
    for p in (c, s):
        p.add_argument("--base", help="the page that the address stands on, for short addresses such as /login")
        p.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="run the public test cases and write the page")
    d.add_argument("--out", default="demo/index.html")
    a = ap.parse_args()
    if a.cmd == "demo":
        from .demo import write
        write(Path(a.out))
        return
    if a.base:
        from .browser import Refused, read
        try:
            read(a.base)
        except Refused as e:
            sys.exit(f"hosttwist: a browser refuses the base address: {e}.")
    if a.cmd == "check":
        found = [(0, compare(a.url, a.base))]
        total = 1
    else:
        try:
            raw = sys.stdin.buffer.read() if a.file == "-" else Path(a.file).read_bytes()
        except OSError as e:
            sys.exit(f"hosttwist: cannot read {a.file}: {e.strerror}")
        lines = [(i, x.rstrip("\r")) for i, x in enumerate(raw.decode("utf-8", "replace").split("\n"), 1)]
        lines = [(i, x) for i, x in lines if x.strip()]
        total = len(lines)
        found = [(i, t) for i, x in lines if (t := compare(x, a.base)).twisted]
    if a.json:
        rows = [t.json() | ({"line": i} if i else {}) for i, t in found]
        print(json.dumps(rows[0] if a.cmd == "check" else rows, indent=1))
    else:
        for i, t in found:
            show(t, f"line {i}: " if i else "")
        if a.cmd == "scan":
            print(f"{total} addresses, {len(found)} twisted")
    sys.exit(1 if any(t.twisted for _, t in found) else 0)


if __name__ == "__main__":
    main()
