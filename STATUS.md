# Status: done

- **Tests, from a clean copy:** `64 passed in 1.61s`
- **Demo:** `uv run hosttwist demo` (under 1 second, offline, same page from a clean copy)
- Run on 2026-12-31 with Python 3.12.3.

| Criterion | Evidence |
|---|---|
| 1. Browser rules | 500 of 500 set-aside cases, scored once; `test_all_public_cases` runs all 987 |
| 2. Kinds | `test_kinds` |
| 3. Reasons | `test_every_twist_has_a_reason` |
| 4. Strange input | `test_strange_input` |
| 5. Program | `test_check_and_scan` |
| 6. Comparison | README table; `study/test.json`, `study/fuzz.json`, `study/links.json`; Chrome 158 gives the same answer for 950 of 987 cases and 19,770 of 20,000 random addresses |
| 7. Demo | `test_demo` |

## Known gaps

- "Browser" means the URL Standard. Chrome differs from it at the edges, mostly by accepting a space in the host.
- A single strict pattern that refuses all unusual addresses misses nothing. The README says so.
- One simple method had a fault and was corrected, then the table was scored again. The tool itself did not change after it was frozen.
- Only Python's urllib.parse is compared.
