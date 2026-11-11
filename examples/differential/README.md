# Differential example

This fictional example compares an original SQLite aggregation with a refactor on the same CSV. A group containing only a null amount returns `0` before and `null` after. That is a behavior change; the example does not decide which version is correct.

From the BugSeed repository:

```powershell
python bugseed.py examples/differential/case.json --out new-diff-export
python new-diff-export/replay.py
```

The five-row input should shrink to the single `C,` row. The exported folder includes `differential.py`, `before.py`, `after.py`, the CSV fixture, the manifest, a review inventory and replay script. To see the comparison category and counts, run `python differential.py before.py after.py transactions.csv` inside the export; it exits 1 on a difference by design.

For a new case, place two side-effect-free Python scripts beside the manifest and list them in `files`. Each must accept the same fixture paths and print exactly one JSON object:

```json
{"schema": [["store_id", "text"], ["total", "number"]], "rows": [["C", null]]}
```

The runner treats schema order and type labels as significant. It ignores output row order but counts duplicates. Values use exact JSON comparison: `null` differs from `0`, and there is no numeric tolerance yet. Transformation crashes or invalid output produce a different marker and are rejected by the selected difference oracle. The author must choose a distinct failure marker if they want to preserve a more specific discrepancy than the `rows` category. The scripts are trusted local code and must be reviewed before sharing.
