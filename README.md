# hosttwist

A program checks a link with Python's `urllib.parse`, sees a harmless host, and lets it through. Then someone clicks it and the browser goes to another host, because browsers follow other rules. hosttwist reads an address by both sets of rules and says where they part.

![One address, and the two hosts it leads to](demo/screenshot.png)

## Quick start

```sh
uv run hosttwist demo                                            # all public test cases, under a second
uv run hosttwist check 'https://evil.example\@good.example/'
uv run hosttwist check '/\evil.example' --base https://good.example/login
uv run hosttwist scan links.txt                                  # one address on each line
uv run pytest
```

```
https://evil.example\@good.example/
    other host: both accept it, and they read different hosts
    browser  evil.example
    Python   good.example
    - A browser treats \ like /. Python treats it as an ordinary letter.
```

`--json` gives the same for scripts. The exit code is 1 when something is twisted. In Python: `from hosttwist.compare import compare`.

| Kind | Meaning |
|---|---|
| other host | both accept it, and they read different hosts |
| other spelling | the same host written differently, so a block list that compares text misses it: `0x7f.1` is `127.0.0.1` |
| only browser | a browser opens it, Python sees no host or stops |
| only python | Python accepts it, a browser refuses it |

## How it works

`browser.py` follows the parsing steps of the [URL Standard](https://url.spec.whatwg.org/) as far as they decide the host: slashes and backslashes, logins, ports, `%` codes, international names, IPv4 and IPv6 in all their forms, and short addresses on a base page. It notes each step that changed something. `compare.py` asks Python's own `urllib.parse`, puts the two hosts side by side, and turns the notes into reasons. Only fixed rules are used, and no language model.

## Measured results

**Are the browser rules right?** I split the 987 public cases before opening them, wrote the rules with 487 in view, froze them, and scored the other 500 once: 500 right. The bundled demo runs all 987 again. For international names, 1,337 of 1,338 set-aside cases were right. The one left is the empty text.

**Does it find the twisted ones?** Python 3.12.3. The random addresses and the links were judged by Node 24.15.0, whose address reader follows the same standard.

| Method | 500 set-aside cases: found | false alarms | 20,000 random addresses: found | false alarms | 3,001 ordinary links: false alarms |
|---|---|---|---|---|---|
| **hosttwist** | 157 of 157 | 0 | 8,436 of 8,441 | 9 | 0 |
| Refuse all but plain addresses (one pattern) | 157 of 157 | 319 | 8,441 of 8,441 | 11,204 | 0 |
| Look for odd signs (one pattern) | 142 of 157 | 265 | 8,379 of 8,441 | 10,923 | 21 |
| Tidy it, then ask Python again | 130 of 157 | 73 | 7,852 of 8,441 | 4,187 | 0 |

**If your program may refuse every address that is not plain, do that.** The strict pattern misses nothing. hosttwist is for when you must accept unusual addresses, or want to know what went wrong.

On 17 random addresses hosttwist and Node differ. All have a broken `xn--` name. The standard now accepts these when the whole name is plain ASCII, the public cases say the same, and Node still refuses them.

**And a real browser?** I also asked an installed Chrome 158. It gave the same host or refusal as hosttwist for 950 of the 987 public cases, 19,770 of the 20,000 random addresses, and all 3,001 ordinary links. It mostly differs by accepting what the standard refuses, above all a space inside the host. Judged by Chrome, hosttwist found 8,433 of 8,529 twisted random addresses, with 12 false alarms, and 307 of 318 in the public cases, with 10 false alarms.

A note on the scoring: the "odd signs" pattern had a fault that made it look much worse. I corrected it and scored the table again. hosttwist did not change after it was frozen.

## Limits

- The cases and the random addresses are odd on purpose. None of the 3,001 ordinary links was twisted, so these numbers don't say how common such links are.
- It never opens an address, so it can't see redirects, and it doesn't know if a site is dangerous.
- It doesn't warn about names that only look alike, such as a Cyrillic "а" in a Latin name.
- Python's side is the version you run. Later versions may read some addresses differently.
- "Browser" here means the standard. Real browsers differ from it at the edges, as the Chrome figures show. The page asks your own browser about each example.

## Reproduce

```sh
sh scripts/fetch.sh
uv run python scripts/study.py test
for s in test fuzz links; do uv run python scripts/twists.py $s; done
# scripts/judge_chrome.cjs and scripts/chrome.py repeat the Chrome check
```

Sources and licences: [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT.
