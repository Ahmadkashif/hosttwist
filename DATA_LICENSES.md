# Data and sources

| What | Licence, with the page read on 2026-12-31 | How fetched, 2026-12-31 | In this repo |
|---|---|---|---|
| Web Platform Tests, `url/resources/urltestdata.json`, https://github.com/web-platform-tests/wpt | "The 3-Clause BSD License", `LICENSE.md` there | one file from raw.githubusercontent.com | yes, unchanged, 252 KB, with its licence, in `src/hosttwist/bundled/` |
| Web Platform Tests, `toascii.json` and `IdnaTestV2.json` | the same | the same | no, only counts |
| Links in https://github.com/sindresorhus/awesome | "CC0 1.0 Universal", `license` | its readme | no, only counts |
| Links in https://github.com/vinta/awesome-python | "Creative Commons Attribution 4.0 International License (CC BY 4.0)", `LICENSE` | its README | no, only counts |
| Links in https://github.com/EbookFoundation/free-programming-books | "Attribution 4.0 International", `LICENSE` | one list | no, only counts |

**Rules.** URL Standard, WHATWG, https://url.spec.whatwg.org/, read 2026-12-31 from its source at https://github.com/whatwg/url. The code was written for this project from the steps there.

**Dependency.** `idna`, BSD-3-Clause (https://pypi.org/project/idna/). It brings the Unicode table for international names.

**Made up.** The 20,000 random addresses come from `scripts/make_fuzz.py`. The examples on the page use names that are reserved for examples.
