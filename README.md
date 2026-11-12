# BugSeed (working name)

BugSeed turns a data-dependent failure into a smaller, replayable example. This is a local Python prototype, not a published product. It accepts a reproduction script, CSV or JSONL inputs, and a precise failure signature. It removes records, tries declared CSV value substitutions and JSON object-key deletions, and reruns the script after every change. The export is a normal folder that another developer can run without installing BugSeed.

Start with the [private v1 status](docs/V1_STATUS.md) for the implemented workflow, the [viability scorecard](docs/VIABILITY_SCORECARD.md) for the advantages, disadvantages and kill criteria, and the [completion audit](docs/COMPLETION_AUDIT.md) for requirement-by-requirement evidence.

## See it work in three commands

After installing this private checkout in an isolated Python 3.11+ environment:

```powershell
bugseed-new-differential --example null --out my-first-case
bugseed-check my-first-case/case.json
bugseed my-first-case/case.json --out my-first-export
```

The first command creates a safe fictional missing-value regression. The second
should say `READY`; the third shows the row reduction and exact paths for review
and replay. Run `python my-first-export/replay.py`, then open
`my-first-export/review.html` in a browser. The plain-text `review.md` and
machine-readable `review.json` are also retained. Try `--example duplicates` or `--example filter`
for other fictional cases; `filter` infers JSONL. Default output is written for
people. Add `--json` to `bugseed-check` or `bugseed` for automation.

To author a real permitted case, omit `--example`. The generated
`START_HERE.md` points to the only three things to edit: the fixture and the two
`transform()` functions. The comparator and manifest are plumbing unless the
case needs a different contract.

The [product direction and credit decision](docs/PRODUCT_DIRECTION.md) compares BugSeed with a differential debugger, BackfillGuard and Spark Regression CI. The [market assessment](docs/MARKET_ASSESSMENT.md) explains likely users, repeat use, competitors, and validation gates. The motivating problem, planned user experience, feature map, architecture, risks, and release gates are in [docs/PRODUCT_SPEC.md](docs/PRODUCT_SPEC.md). The [synthetic usability trials](usability/SYNTHETIC_TRIALS.md) record three isolated first-use and three repeat-use workflows; the [edge-case report](usability/EDGE_CASES.md) records adversarial paths and defects. Neither is human validation. The [private pilot guide](docs/PILOT_GUIDE.md) defines the independent authoring test but has not been run. The [differential benchmark](benchmarks/DIFFERENTIAL_2026-11-11.md) reports three local before/after examples and two Spark proofs. The [fictional-case benchmark](benchmarks/BENCHMARK_2026-11-10.md) records five other cases and the quote-fidelity fix. The [public upstream benchmark](benchmarks/PUBLIC_CASES.md) records three pinned DuckDB runs and a `dfshrink` comparison. The earlier research and feasibility experiments are in `../outputs/idea-research-2026-11-09/`.

## Try the fictional demo

Requires Python 3.11 or newer. No packages are required.

For an isolated command-line install, run `python -m pip install .` in a virtual environment from this folder, then use `bugseed examples/join_fanout/case.json --out demo-export`. The installed command and the direct `python bugseed.py` route run the same code. The exported replay does not require BugSeed.

From this folder:

```powershell
python bugseed.py examples/join_fanout/case.json --out demo-export
python demo-export/replay.py
```

The demo starts with 10 orders and 6 profiles. It should export 1 order and 2 profiles, retain the join overcount, reject a proposed amount replacement that repairs the bug, and accept the identifier substitutions. Open `demo-export/report.json` for the candidate history. `demo-export/README.md` tells a recipient how to replay it. The folder name must be new so a previous export cannot be overwritten by accident.

Run the checks with `python -m unittest discover -s tests -v`.

To start a new before/after case after an isolated install, run `bugseed-new-differential --out PATH_TO_NEW_FOLDER`; add `--format jsonl` for JSON Lines instead of CSV. It creates a runnable equal baseline, a manifest, fictional fixture, two small wrappers, the duplicate-sensitive comparator and `START_HERE.md`. It never overwrites an existing path. Edit the two `transform()` functions and fixture until `bugseed-check` says `READY`; BugSeed deliberately refuses to reduce the untouched equal starter.

Run `bugseed-check PATH_TO_CASE/case.json` before reduction. It validates the manifest, executes the trusted baseline once, reports only the classified outcome and record counts, and exits 0 only when the exact selected failure is ready. It does not reduce or export data. Exit 1 means the valid case passed or produced a different outcome; exit 2 means validation or execution setup failed.

The [differential example](examples/differential/README.md) shows two transformation scripts on the same input. Its reusable runner compares schemas and duplicate-sensitive output rows, then BugSeed reduces the input while preserving the selected difference. The [differential benchmark](benchmarks/DIFFERENTIAL_2026-11-11.md) also records a controlled local PySpark 4.2 function proof, a documented Spark 3.5.7→4.2.0 ANSI-default proof, and two bounded persistent-worker optimizations. Engine errors are structured behavior while launch and runner failures remain separate; final verification and exported replay still use fresh processes. A safe general PySpark adapter and CI integration remain planned.

## Bring a case

Put `case.json`, one Python reproduction script, and one or more CSV or JSONL files in the same directory. JSONL inputs contain one JSON object per line. The script must exit with a nonzero code and print a distinctive marker to stderr when the *selected* bug happens. It should give a different marker for a different failure. The [demo manifest](examples/join_fanout/case.json) shows the CSV format; the [DuckDB JSONL case](benchmarks/public/duckdb_parquet_json_19366/case.json) shows the JSONL format.

```json
{
  "version": 1,
  "script": "reproduce.py",
  "command": ["{python}", "{script}", "{input:orders}"],
  "inputs": [{"name": "orders", "path": "orders.csv", "format": "csv"}],
  "failure": {"exit_code": 1, "stderr_regex": "BUGSEED:MY_BUG"},
  "timeout_seconds": 5,
  "max_checks": 200,
  "replacements": [
    {"name": "customer", "columns": ["orders.customer_id"]}
  ]
}
```

Run `python bugseed.py path/to/case.json --out path/to/new-export`. Inputs and the reproduction script are copied into temporary working directories for candidate checks. The source files are never edited. The supplied script is executed as code on your machine, so use cases you trust.

The replacement declaration groups columns that contain the same kind of identifier. A group uses one stable mapping across all its columns, preserving equality and joins. The prototype replaces nonempty strings with tokens such as `bugseed_customer_1` and accepts the result only if the selected failure still occurs. A failed replacement is recorded and the original values remain. This is **not** anonymization or a privacy guarantee.

The export contains `case.json`, the reduced inputs, the reproduction script, `replay.py`, `report.json`, a short README, and the same local inventory as formatted `review.html`, plain-text `review.md`, and machine-readable `review.json`. An optional `requirements.txt` pin is copied when named in the manifest; BugSeed never installs it automatically. The inventory lists files and hashes, CSV column and JSONL field-path counts, source-matching values, simple value-shape cues, and code/manifest line numbers with possible credential or path cues. It does **not** copy cell values into the review text. Review **every file** before sending it anywhere; cues can miss sensitive information. The exported script may contain secrets, and structural facts or remaining values may still be sensitive.

Kishan's prepared fictional [owner review trial pack](usability/owner_trials/README.md)
contains a two-input fanout, a nested JSON trigger and a cross-file pending-refund
case. Its answer key is separate so the reduced witness can be judged first.

## Current limits

- CSV and JSONL records are reduced one input at a time. JSONL object keys are also tried for deletion. JSONL array-element, scalar-value, raw JSON document, Parquet, SQL text, and automatic relationship reduction are future work.
- The user supplies the reproduction and selected failure marker. The tool does not infer root cause.
- The differential scaffold reduces file-format boilerplate but cannot write or validate the participant's transformation logic or decide which behavior is correct.
- The runner uses temporary folders and timeouts, but it is not a security sandbox. A trusted reproduction script can still access the host.
- The failure signature is exit code plus stderr regex. A matching signature can still represent a different underlying cause, so review the reduced case.
- The final pass revisits all inputs and, when the budget permits, checks that deleting any single remaining record or JSONL object key loses the selected failure. `row_minimality_proven` and `json_key_minimality_proven` record these narrow properties. They do not establish global minimality, causal identity, or privacy safety. If the budget runs out, the report says so.
- The sample is fictional. This prototype has not been piloted on a user's private data or tested for adoption.
- Untouched CSV rows retain their original quoting and line endings; untouched JSONL lines retain their bytes. Rows changed by replacement or JSON key deletion are reserialized and must pass the selected-failure check.

## Read the project in a browser

Open `docs_site/dist/index.html` in a browser, or run `python docs_site/open.py` to open it. This is a static local copy of the benchmark reports, product specification, README, and sample export review. It has no server, login, analytics, external scripts, or GitHub connection. Rebuild after editing Markdown with the pinned dependency and `python docs_site/build.py` as described in [docs_site/README.md](docs_site/README.md).

The proposed project license is MIT in [LICENSE](LICENSE). The working repository is [Kishanr7/bugseed](https://github.com/Kishanr7/bugseed) with private visibility. Do not make it public, publish a release, add collaborators, or share pilot materials without Kishan's explicit instruction.
Contribution rules and fixture-provenance requirements are in [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities through the private route in [SECURITY.md](SECURITY.md), never through an issue containing sensitive data.
