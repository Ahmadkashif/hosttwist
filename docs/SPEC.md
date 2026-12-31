# hosttwist: spec

**User.** A developer whose Python program checks links that other people send, and whose users then open them in a browser.

**Core idea.** Read each address twice, by the browser's rules and by Python's, and say where the two part.

## Criteria

1. The browser reading gives the expected host or refusal for the public Web Platform Tests cases, half of which were set aside until the rules were frozen.
2. Each address gets one kind: same, other host, other spelling, only a browser finds a host, only Python accepts it.
3. Every difference comes with a reason in plain words.
4. Strange input, such as broken Unicode or very long text, never makes it fail.
5. It checks one address or a file of them, prints hidden characters as codes, and gives an exit code and JSON for use in scripts.
6. It is compared with three simple methods on tricky and on ordinary addresses, and with a real Chrome.
7. The demo runs all public cases live, offline.

## Out of scope

Opening the address, redirects, names that only look alike, judging if a site is dangerous, and other languages than Python.
