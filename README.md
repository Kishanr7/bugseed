# BugSeed (working name)

BugSeed turns a data-dependent failure into a smaller, replayable example. This is a local Python prototype, not a published product. It accepts a reproduction script, CSV inputs, and a precise failure signature. It removes rows and tries declared value substitutions, rerunning the script after every change. The export is a normal folder that another developer can run without installing BugSeed.

The [market assessment](docs/MARKET_ASSESSMENT.md) explains likely users, repeat use, competitors, and validation gates. The motivating problem, planned user experience, feature map, architecture, risks, and release gates are in [docs/PRODUCT_SPEC.md](docs/PRODUCT_SPEC.md). The [fictional-case benchmark](benchmarks/BENCHMARK_2026-11-10.md) records five new cases and the quote-fidelity fix. The [public upstream benchmark](benchmarks/PUBLIC_CASES.md) records three pinned DuckDB runs and a `dfshrink` comparison. The earlier research and feasibility experiments are in `../outputs/idea-research-2026-11-09/`.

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

## Bring a case

Put `case.json`, one Python reproduction script, and one or more CSV files in the same directory. The script must exit with a nonzero code and print a distinctive marker to stderr when the *selected* bug happens. It should give a different marker for a different failure. The [demo manifest](examples/join_fanout/case.json) shows the complete format.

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

The export contains `case.json`, the reduced CSV files, the reproduction script, `replay.py`, `report.json`, a short README, and a local `review.md` / `review.json` inventory. An optional `requirements.txt` pin is copied when named in the manifest; BugSeed never installs it automatically. The inventory lists files and hashes, per-column nonempty and distinct counts, cells still matching source values, simple value-shape cues, and code/manifest line numbers with possible credential or path cues. It does **not** copy cell values into the review text. Review **every file** before sending it anywhere; cues can miss sensitive information. The exported script may contain secrets, and structural facts or remaining values may still be sensitive.

## Current limits

- CSV rows are reduced one table at a time. JSON, nested fields, SQL text reduction, and automatic relationship discovery are future work.
- The user supplies the reproduction and selected failure marker. The tool does not infer root cause.
- The runner uses temporary folders and timeouts, but it is not a security sandbox. A trusted reproduction script can still access the host.
- The failure signature is exit code plus stderr regex. A matching signature can still represent a different underlying cause, so review the reduced case.
- The final pass revisits all tables and, when the budget permits, checks that deleting any single remaining row loses the selected failure. `row_minimality_proven` records this narrow property. It does not establish global minimality, causal identity, or privacy safety. If the budget runs out, the report says so.
- The sample is fictional. This prototype has not been piloted on a user's private data or tested for adoption.
- Untouched CSV rows retain their original quoting and line endings. Rows changed by replacement are reserialized and must pass the selected-failure check.

## Read the project in a browser

Open `docs_site/dist/index.html` in a browser, or run `python docs_site/open.py` to open it. This is a static local copy of the benchmark reports, product specification, README, and sample export review. It has no server, login, analytics, external scripts, or GitHub connection. Rebuild after editing Markdown with the pinned dependency and `python docs_site/build.py` as described in [docs_site/README.md](docs_site/README.md).

The proposed project license is MIT in [LICENSE](LICENSE). The repository is local and has no GitHub remote. Keep it private until Kishan explicitly authorizes a push.
