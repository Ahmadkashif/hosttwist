"""Random tricky addresses. `make_fuzz.py SEED COUNT OUT.json`. The answers come from Node, see judge.mjs."""
import json
import random
import sys

seed, count, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
r = random.Random(seed)
NAMES = ["example.com", "good.example", "evil.example", "a.b.example.org", "localhost", "EXAMPLE.com", "shop.example.", "münchen.example", "例え.example", "faß.example", "xn--mnchen-3ya.example", "ｅｘａｍｐｌｅ.com", "exa%6Dple.com", "ex%2Eample.com", "a_b.example", "my-shop.example", "ex\u00adample.com", "ⓔxample.com", "example。com"]
IPS = ["127.0.0.1", "127.1", "0x7f.1", "0177.0.0.1", "2130706433", "0x7f000001", "10.0.0.256", "192.168.0.1.", "1.2.3.4.5", "[::1]", "[0:0:0:0:0:0:0:1]", "[::ffff:127.0.0.1]", "[::1", "[1:2:3]", "１２７.0.0.1", "127.0.0.1.example.com", "09.1", "1.2.3"]
SCHEMES = ["http", "https", "HTTPS", "ftp", "ws", "file", "foo", "javascript", "mailto"]
SLASH = ["//"] * 12 + ["/", "", "///", "\\\\", "/\\", "\\/", "////"]
MIX = ["@", ":", "\\", "/", "?", "#", "%", " ", "\t", "\n", "%00", "%2f", "%40", "[", "]", ".", "..", "|", "^", "<", "\u200b", "\u3000", "：", "／", "0", "a"]
TAIL = ["", "/", "/path", "/a/../b", "?q=1", "#x", "/@evil.example", "?u=@evil.example", "\\@evil.example", "#@evil.example", ":80/", ":443", ":", ":65536/", ":8a/", "/ "]


def one():
    host = r.choice(NAMES + IPS)
    login = r.choice([""] * 6 + ["user@", "user:pw@", "good.example@", "a@b@", "good.example:80@", "x\\@", "@"])
    if r.random() < 0.2:
        text = r.choice(["//", "/\\", "\\\\", "/", "", "///"]) + login + host + r.choice(TAIL)
    else:
        text = r.choice(SCHEMES[:5] * 3 + SCHEMES) + ":" + r.choice(SLASH) + login + host + r.choice(TAIL)
    for _ in range(r.choice([0, 0, 0, 1, 1, 2])):
        i = r.randrange(len(text) + 1)
        text = text[:i] + r.choice(MIX) + text[i:]
    base = r.choice([None, None, None, "https://site.example/dir/page"])
    return {"input": text, "base": base}


seen, cases = set(), []
while len(cases) < count:
    c = one()
    key = (c["input"], c["base"])
    if key not in seen:
        seen.add(key)
        cases.append(c)
json.dump(cases, open(out, "w"), ensure_ascii=False)
