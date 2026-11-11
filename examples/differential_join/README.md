# Two-input differential join example

The original SQL first deduplicates customer profiles before joining orders. The refactor joins every profile, so duplicate profiles double one customer's amount. Both scripts receive the same `orders.csv` and `profiles.csv` fixtures and print the same schema; the generic runner compares output row bags.

From the BugSeed repository:

```powershell
python bugseed.py examples/differential_join/case.json --out new-join-export
python new-join-export/replay.py
```

The fictional 4-order/5-profile input currently reduces to one order and two matching profiles in 16 checks. The exported folder includes both transformations, their shared loader, both inputs, the runner and review files. This is a local SQLite feasibility case, not a PySpark benchmark or a user-authored reproduction.
