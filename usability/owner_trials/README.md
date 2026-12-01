# Owner review trial pack

These three fictional cases were written for the project owner's own first
review. They test whether BugSeed's reduction, review inventory and standalone
handoff are understandable. They contain no production or
personal data. They do **not** test independent authoring because the cases and
oracles are already prepared.

Do not open `ANSWER_KEY.md` until you have reviewed all three exports.

## Easiest Windows route

Open this folder in File Explorer and double-click `RUN_TRIAL_1.cmd`. It needs
the Windows `py` launcher with Python 3.11 or newer. It creates or reuses an
isolated Python environment in `.trial-runs` at the repository root, runs
check → reduce → replay, gives the export a new timestamped name, and opens
formatted `review.html`.

On any system, you can run the same script from the repository root instead:

```text
python usability/owner_trials/run_trial.py 1
```

Use `2` or `3` instead of `1` only after finishing the earlier trial. If a step
fails, the window says which one. Don't edit the case to make it pass.

## Before starting

The commands below are the manual alternative. They assume you installed
BugSeed into `.venv` at the repository root, as in the main README, and that
you run PowerShell from the repository root:

```powershell
$Repo = (Get-Location).Path
$TestRoot = "$Repo\.trial-runs"
$Venv = "$Repo\.venv"
$Trials = "$Repo\usability\owner_trials"
```

Each output folder must be new. If you already used a name, choose another
suffix rather than overwriting it.

## Trial 1: invoice-region fanout

Symptom: a posted invoice is emitted more than once because reference data has
multiple active matches.

```powershell
& "$Venv\Scripts\bugseed-check.exe" "$Trials\01_invoice_region_fanout\case.json"
& "$Venv\Scripts\bugseed.exe" "$Trials\01_invoice_region_fanout\case.json" --out "$TestRoot\trial-01-export"
& "$Venv\Scripts\python.exe" "$TestRoot\trial-01-export\replay.py"
Invoke-Item "$TestRoot\trial-01-export\review.html"
```

Before continuing, write down the retained row count for each input, whether
the identifiers were replaced, and whether the remaining relationship explains
the fanout.

## Trial 2: nested JSON routing trigger

Symptom: one event takes an unsupported legacy route only for a particular
payload version.

```powershell
& "$Venv\Scripts\bugseed-check.exe" "$Trials\02_nested_json_routing\case.json"
& "$Venv\Scripts\bugseed.exe" "$Trials\02_nested_json_routing\case.json" --out "$TestRoot\trial-02-export"
& "$Venv\Scripts\python.exe" "$TestRoot\trial-02-export\replay.py"
Invoke-Item "$TestRoot\trial-02-export\review.html"
```

Inspect both `review.html` and `events.jsonl`. Record which nested paths remain,
which irrelevant paths disappeared, and whether the review makes that clear
without showing values.

## Trial 3: pending refund included in balance

Symptom: a pipeline subtracts a pending refund from a captured payment even
though only settled refunds should affect the balance.

```powershell
& "$Venv\Scripts\bugseed-check.exe" "$Trials\03_pending_refund\case.json"
& "$Venv\Scripts\bugseed.exe" "$Trials\03_pending_refund\case.json" --out "$TestRoot\trial-03-export"
& "$Venv\Scripts\python.exe" "$TestRoot\trial-03-export\replay.py"
Invoke-Item "$TestRoot\trial-03-export\review.html"
```

Record the retained row count in each file, whether the cross-file payment
identifier still matches, and whether the package communicates the business
error without needing the original fixture.

## What to report

For each trial, write down:

1. the human-readable terminal output from `bugseed-check`, `bugseed`, and
   replay;
2. your predicted minimal witness before reading the answer key;
3. anything confusing in `review.html`;
4. whether you could hand the export to another engineer confidently; and
5. the contents of the reduced CSV/JSONL files (all values are fictional).

After recording those observations, compare them with `ANSWER_KEY.md`. A hash
or check-count difference alone is not a failure; the retained relationship
and successful fresh replay are the important outcomes.
