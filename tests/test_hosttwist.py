import json
import re
import subprocess
import sys

import pytest

from hosttwist.browser import Refused, host, read
from hosttwist.compare import compare
from hosttwist.demo import EXAMPLES, cases, score

BASE = "https://good.example/login"


# 1. The browser's rules
def test_all_public_cases():
    wrong = []
    for c in cases():
        want = None if c.get("failure") else (c["protocol"], c["hostname"])
        try:
            r = read(c["input"], c.get("base"))
            got = (r.scheme + ":", r.host or "")
        except Refused:
            got = None
        if got != want:
            wrong.append((c["input"], c.get("base"), want, got))
    assert wrong == []


@pytest.mark.parametrize("text,want", [
    ("0x7f.1", "127.0.0.1"), ("0177.0.0.1", "127.0.0.1"), ("1.2.3", "1.2.0.3"), ("4294967295", "255.255.255.255"),
    ("127.0.0.1.example", "127.0.0.1.example"), ("%31%32%37.0.0.1", "127.0.0.1"), ("１２７.0.0.1", "127.0.0.1"),
    ("[1:0:0:2:0:0:0:3]", "[1:0:0:2::3]"), ("[::ffff:1.2.3.4]", "[::ffff:102:304]"), ("[1:0:2:3:4:5:6:7]", "[1:0:2:3:4:5:6:7]"),
    ("MÜNCHEN.example", "xn--mnchen-3ya.example"), ("a。b", "a.b"), ("ex\u00adample", "example"),
])
def test_hosts(text, want):
    assert host(text) == want


@pytest.mark.parametrize("text", ["1.2.3.256", "256.1.1.1", "4294967296", "1.2.3.4.5", "09", "a.0x1g.1", "[::1", "[1::2::3]", "[1:2:3:4:5:6:7:8:9]", "[::1.2.3.04]", "[%31::1]", "a b", "a%00b", "a%2fb", "\u00ad", "a\u200cb", "[]", "1" * 6000])
def test_refused_hosts(text):
    with pytest.raises(Refused):
        host(text)


# 2 and 3. The kinds, with a reason
@pytest.mark.parametrize("url,base,kind,browser,python,word", [
    ("https://evil.example\\@good.example/", None, "other host", "evil.example", "good.example", "\\"),
    ("/\\evil.example", BASE, "other host", "evil.example", "good.example", "\\"),
    ("///evil.example", BASE, "other host", "evil.example", "good.example", "slashes"),
    ("/\t/evil.example", BASE, "same", "evil.example", "evil.example", ""),
    ("https:evil.example", None, "only browser", "evil.example", "", "slashes"),
    ("https:evil.example", BASE, "same", "good.example", "good.example", ""),
    ("http://2130706433/", None, "other spelling", "127.0.0.1", "2130706433", "IPv4"),
    ("http://ev%69l.example/", None, "other spelling", "evil.example", "ev%69l.example", "codes"),
    ("http://1.2.3.256/", None, "only python", None, "1.2.3.256", "refuses"),
    ("http://[::1]/", None, "same", "[::1]", "::1", ""),
    ("http://[0::1]/", None, "other spelling", "[::1]", "0::1", "IPv6"),
    ("HTTP://User:pw@Good.Example:80/@evil.example", None, "same", "good.example", "good.example", ""),
    ("http://a:99999/", None, "same", None, None, ""),
    ("mailto:someone@good.example", None, "same", "", "", ""),
])
def test_kinds(url, base, kind, browser, python, word):
    t = compare(url, base)
    assert (t.kind, t.browser, t.python) == (kind, browser, python)
    assert (word in " ".join(t.why)) and bool(t.why) == t.twisted


def test_every_twist_has_a_reason():
    for c in cases():
        t = compare(c["input"], c.get("base"))
        assert bool(t.why) == t.twisted


# 4. Strange input never breaks it
@pytest.mark.parametrize("url", ["", " ", "://", "http://", "http://\ud800/", "http://a:" + "9" * 5000, "[", "http://%", "http://[", "http://]", "x" * 50000, "http://" + "a." * 5000, "\0", "http://xn--/", "http://\u0301a/"])
def test_strange_input(url):
    compare(url)
    compare(url, BASE)


# 5. The program
def cli(*a, **k):
    return subprocess.run([sys.executable, "-m", "hosttwist.cli", *map(str, a)], capture_output=True, text=True, **k)


def test_check_and_scan(tmp_path):
    r = cli("check", "https://evil.example\\@good.example/")
    assert r.returncode == 1 and re.search(r"browser +evil\.example\n +Python +good\.example", r.stdout)
    assert cli("check", "https://good.example/").returncode == 0
    f = tmp_path / "links.txt"
    f.write_text("https://good.example/\r\n\nhttp://0x7f.1/\nhttp://a\x1bb/\n")
    r = cli("scan", f)
    assert r.returncode == 1 and "line 3:" in r.stdout and "line 1:" not in r.stdout and "3 addresses, 2 twisted" in r.stdout
    assert "\x1b" not in r.stdout  # hidden characters are never printed raw
    assert [x["line"] for x in json.loads(cli("scan", "-", "--json", input=f.read_text()).stdout)] == [3, 4]
    assert json.loads(cli("check", "/\\evil.example", "--base", BASE, "--json").stdout)["browser"] == "evil.example"
    assert "refuses the base" in cli("check", "/", "--base", "nonsense").stderr
    assert "cannot read" in cli("scan", tmp_path / "no").stderr


# 6. The demo
def test_demo(tmp_path):
    right, n, kinds = score()
    assert right == n == 987 and sum(kinds.values()) == n
    p = tmp_path / "x.html"
    assert cli("demo", "--out", p).returncode == 0
    t = p.read_text()
    assert "{{" not in t and not re.search(r'(?:src|href)="http', t)
    assert {compare(u, b).kind for u, b in EXAMPLES} == {"same", "other host", "other spelling", "only browser", "only python"}
