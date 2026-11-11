# First independent-case benchmark — 10 November 2026

This is a **small local benchmark of cases separate from the original join-fanout demo**. All five cases are fictional, authored after the first prototype, and use Python's standard library. They are not independent users' reports or evidence of adoption. The quoted-empty case adapts a representation distinction discussed in [DuckDB issue 25501](https://github.com/duckdb/duckdb/issues/25501); this benchmark does not run DuckDB or claim to reproduce that engine bug.

Run `python benchmarks/run.py` from the repository root. The committed [machine-readable result](results-2026-11-10.json) was produced with Python 3.13.15 on Windows 11. Each case first runs from its raw source files to confirm its declared failure. The script then runs BugSeed and a simple one-row-at-a-time deletion baseline. Both use the same candidate serialization and selected-failure check. The comparator has no replacement feature, so its check counts do not represent an existing reduction product. Times are single local observations, not performance claims.

| Case | What it probes | Source rows → BugSeed rows | BugSeed checks / one-row checks | Result |
| --- | --- | ---: | ---: | --- |
| `event_order` | Update appears before creation of the same entity | 8 → 2 | 10 / 10 | Replayed; witness check passed |
| `decimal_pair` | Binary-float total differs for 0.1 + 0.2 | 6 → 2 | 13 / 8 | Replayed; amount replacement rejected; witness passed |
| `json_payload` | Nested null inside a JSON string field | 5 → 1 | 9 / 7 | Replayed; payload replacement rejected; witness passed |
| `orphan_reference` | Payment references an absent account | 8 → 1 | 11 / 10 | Replayed; original orphan witness passed |
| `quoted_empty` | Bare empty field differs from quoted empty field | 3 → 2 | 8 / 5 | Replayed after raw CSV record preservation; witness check passed |

Every raw source fixture produced its declared marker. All five exported packages passed their standalone replay and a second case-specific check of the intended witness. The one-row baseline reached the same row count in every case. A final cross-table deletion pass now verified that no single remaining row can be removed while preserving the selected signature; it does not prove global minimality or causal identity. BugSeed tied the baseline's check count in one case and used more in four. These five cases do not establish superior reduction quality or speed.

The orphan marker is deliberately broad. A separate control with a *different* payment made orphaned also matches the marker. The actual BugSeed export retained the original orphan payment, but the control demonstrates that an exit code and regex alone can accept a changed causal witness. A real case should use a tighter oracle or additional controls, then inspect the export.

The JSON payload case contains an email-shaped string in a separate `note` column. BugSeed replaced the configured sender column, but the unconfigured note survived. The new local review file flagged one email-shaped value in `note` and reported source-matching cells without copying the value into the review text. The JSON payload itself remained unchanged because replacing it removed the selected failure. This demonstrates why automatic substitutions are insufficient to declare an export safe.

## Limits and next decisions

- This is five hand-authored cases, not the planned ten-case public benchmark or a user pilot. The earlier proposed eight-of-ten gate has **not** been evaluated.
- The first run could not handle `quoted_empty` because CSV parse/write erased the quote distinction. The current adapter retains raw records for untouched rows, so this case now passes. Rows changed by value replacement are still reserialized and must be checked by the failure oracle.
- Row-only reduction cannot simplify nested JSON. It can find the single row containing a nested trigger, then stops.
- Failure signatures can match changed causes. Case-specific witness checks are benchmark controls; they are not automatically generated for real users.
- Check counts measure executable predicate calls, not authoring effort. The biggest usability risk remains how long a developer takes to write a good reproducer and oracle.
- A separate comparison with `dfshrink` is documented in [PUBLIC_CASES.md](PUBLIC_CASES.md). Shrink Ray did not start in the isolated Windows environment; no SQLreduce comparison was run. The one-row comparator here is only a transparent local baseline.

The next evidence choice is to use more publicly shareable upstream cases and compare the full handoff workflow with established reducers, including the time required to author the oracle and inspect the export.
