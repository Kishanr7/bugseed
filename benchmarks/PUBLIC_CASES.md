# Public upstream case and reducer comparison — 11 November 2026

Three author-generated fixtures were adapted from public DuckDB reports. They run real pinned DuckDB versions, with the issue's reported trigger and a workaround control. They are independent of BugSeed's original synthetic SQL demo. They are **not** reporter attachments, a new upstream bug discovery, or evidence of user adoption. The [machine-readable public results](public-results-2026-11-11.json) and [comparison results](dfshrink-results-2026-11-11.json) are committed beside the scripts.

| Public report and pinned engine | Raw rows → reduced rows | Checks | Fresh replay | Workaround control | Finding |
| --- | ---: | ---: | --- | --- | --- |
| [DuckDB #19366](https://github.com/duckdb/duckdb/issues/19366), 1.4.1 | 4 → 1; 201 → 45 input bytes | 28 | Passed | Parquet V1 passed | Native JSONL isolated one record and removed dispensable object keys. |
| [DuckDB #22153](https://github.com/duckdb/duckdb/issues/22153), 1.5.1 | 4 → 1 | 7 | Passed | Explicit CSV escape passed | BugSeed isolated the row containing a doubled quote. |
| [DuckDB #21000](https://github.com/duckdb/duckdb/issues/21000), 1.4.4 | 20,501 → 20,501 | 50 | Passed | Full dialect sampling passed | The failure depends on many preceding rows. The check budget ended before any reduction. Maintainers closed this report as intended sampling behavior. |

For #19366, a Python wrapper read each JSONL object, created Parquet V2, and required DuckDB's `InvalidInputException` with the reported empty-JSON text. BugSeed retained one fictional nested object and removed dispensable keys. The reduced fixture passed the Parquet V1 control. This is native JSONL record and key reduction, not Parquet or arbitrary JSON document reduction. For #22153, the exact DuckDB `InvalidInputException` class and “unterminated quote” text were required. For #21000, the reproducer required the reported column-count mismatch and auto-detected empty quote setting. All three fresh exports retained the relevant witness and could be replayed in the same pinned environment. Controls used V1, explicit escape, or full sampling on the **reduced** fixture. The #21000 package remains large, which is a poor handoff despite a valid replay.

## Established reducer comparison

`dfshrink` 0.1.2 with Polars 2.1.0 ran on three matching **single-table** fictional cases from the previous benchmark. Its predicate wrote each candidate to CSV and called the same reproduction script and failure regex as BugSeed. It does not do BugSeed's replacement or export-review flow, so only row counts and predicate calls are comparable.

| Case | BugSeed rows / checks | dfshrink rows / calls including final replay | Result |
| --- | ---: | ---: | --- |
| Event ordering | 2 / 10 | 2 / 9 | Both preserved witness |
| Decimal pair | 2 / 13 | 2 / 12 | Both preserved witness |
| JSON field inside CSV | 1 / 9 | 1 / 5 | Both preserved witness |

`dfshrink` reported its minimality check as proven on all three. BugSeed's new final pass also establishes that no single row in the final CSV set can be deleted while preserving its selected signature, when the budget allows. It completed on the three cases above and on #22153; the #21000 budget ended without this property. Neither tool's result establishes global minimality or the same root cause. BugSeed's checks include its value-replacement attempts, final row pass, and final replay; dfshrink's calls include a final replay added by our comparator. The counts and one-run timings do not support a speed claim for either tool. `dfshrink` provides useful row-reduction and regression-code features already; BugSeed's proposed extra work is the multi-input, replacement-validation, review, and recipient handoff path. Those benefits still need user testing.

We also installed Shrink Ray 26.9.13.0 into an isolated Windows virtual environment with its non-model dependencies. Its CLI failed at startup because `shrinkray.process` imports the Unix `resource` module, which is absent on Windows. No Shrink Ray reduction result was obtained. This is an environment compatibility observation, not a quality comparison. [Shrink Ray's own CLI contract](https://github.com/DRMacIver/shrinkray) describes generic file reduction and an optional model mode.

## Reproduce locally

No dependency was installed into the system Python environment. From the canonical workspace root, install pinned DuckDB versions into separate local directories:

```powershell
python -m pip install --target tmp/bugseed-upstream/duckdb-1.5.1 duckdb==1.5.1
python -m pip install --target tmp/bugseed-upstream/duckdb-1.4.4 duckdb==1.4.4
python -m pip install --target tmp/bugseed-upstream/duckdb-1.4.1 duckdb==1.4.1
```

Then from `bugseed/`, run:

```powershell
python benchmarks/public/run.py
```

The runner generates the 20,501-row fictional CSV from `benchmarks/public/duckdb_sampling_21000/generate.py`, sets `PYTHONPATH` separately for each pinned engine, runs all three cases and their controls, and restores the prior `PYTHONPATH`. The generated CSV is ignored by Git. Each export carries a reviewed `requirements.txt` with the engine pin, but installation is a separate human step.

For the single-table comparison, install `dfshrink==0.1.2` into an isolated environment and run `python benchmarks/compare_dfshrink.py` with that environment's interpreter. The runner and exact output are in the repository. The earlier `benchmarks/run.py` remains the standard-library-only synthetic check.

## Decision

The quote-fidelity defect found in the first benchmark is fixed for untouched CSV rows. The public evidence shows two useful record reductions and one scale-dependent case where the current strategy is ineffective. The #19366 JSONL case shows that object-key deletion can simplify a nested trigger while preserving the selected error. The next benchmark should include more genuine upstream reproductions, compare authoring and review time, and test a stricter witness contract. The proposed eight-of-ten gate remains unevaluated because this is not a ten-case public set.
