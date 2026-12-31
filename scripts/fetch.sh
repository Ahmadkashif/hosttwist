#!/bin/sh
# Downloads the public files into data/ and makes the sets that study.py and twists.py read. Needs Node.
set -e
mkdir -p data/wpt data/lists
get() { [ -s "$2" ] || { curl -sSf -A "hosttwist-research/0.1" -o "$2" "https://raw.githubusercontent.com/$1"; sleep 1; }; }
for f in urltestdata toascii IdnaTestV2; do get "web-platform-tests/wpt/master/url/resources/$f.json" "data/wpt/$f.json"; done
get sindresorhus/awesome/main/readme.md data/lists/1.md
get vinta/awesome-python/master/README.md data/lists/2.md
get EbookFoundation/free-programming-books/main/books/free-programming-books-langs.md data/lists/3.md
python3 - <<'P'
import glob, hashlib, json, re
a, b = [], []
for x in json.load(open("data/wpt/urltestdata.json")):
    if isinstance(x, dict):
        h = hashlib.sha256(("hosttwist" + x["input"] + "|" + str(x.get("base"))).encode("utf-8", "surrogatepass")).digest()[0]
        (a if h < 128 else b).append(x)
json.dump(a, open("data/design.json", "w"))
json.dump(b, open("data/test.json", "w"))
links = set()
for f in sorted(glob.glob("data/lists/*.md")):
    links |= set(re.findall(r"\]\((https?://[^\s)]+)\)", open(f).read()))
json.dump([{"input": x, "base": None} for x in sorted(links)], open("data/l1.json", "w"))
P
python3 -c "import json; json.dump([x for x in json.load(open(\"data/wpt/urltestdata.json\")) if isinstance(x, dict)], open(\"data/all.json\", \"w\"))"
python3 scripts/make_fuzz.py 2 20000 data/f2.json
node scripts/judge.mjs data/f2.json data/fuzz.json
node scripts/judge.mjs data/l1.json data/links.json
