# Duplicate-row differential example

The original transformation returns distinct customers. The refactor returns every customer occurrence. The comparator counts duplicate output rows, so two input events for customer `A` reproduce the change while either event alone does not.

From the BugSeed repository:

```powershell
python bugseed.py examples/differential_duplicates/case.json --out new-duplicate-export
python new-duplicate-export/replay.py
```

This fictional case tests output multiplicity and row reduction. It is not an external user case or a PySpark run.
