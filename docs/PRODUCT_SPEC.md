# BugSeed product and prototype specification

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

**Status:** Local prototype with baseline-check and reduction commands, no-overwrite CSV/JSONL differential starters, five fictional failure cases, three public-issue-derived DuckDB reproductions, one manual-oracle differential spike, three generic differential examples, one same-version PySpark proof, one documented cross-version Spark proof and two persistent-worker optimization experiments implemented by 11 November 2026. The [market assessment](MARKET_ASSESSMENT.md) evaluates likely users and repeat use; the [product direction](PRODUCT_DIRECTION.md) evaluates the differential debugger bet. The project name is provisional. Product demand, privacy protection, and use on independent users' failures are unvalidated. Work described as planned below has not been completed by Kishan.

## 1. Problem and desired result

Developers often cannot share the data that triggers a bug. The original input may be too large to inspect, contain customer information, or depend on local environment details. A teammate or maintainer then asks for a small reproduction, and the reporter spends time hand-editing data until the same failure appears. If they remove the wrong row or replace a meaningful value, the bug disappears or turns into a different error. A screenshot or stack trace seldom lets another person run the case.

This problem is visible in the historical [DuckDB issue 19366](https://github.com/duckdb/duckdb/issues/19366) and [DuckLake issue 687](https://github.com/duckdb/ducklake/issues/687). Those reports establish that reproduction handoff can be difficult; they do not prove that this tool would have solved either case. The initial audience is a Python or SQL developer with a deterministic failure and permitted local data. Performance regressions, intermittent failures, distributed systems, and secrets embedded in code are outside the first scope.

**Desired result:** A recipient gets a folder with a small fixture, reproduction code, a declared failure signature, and a command that verifies that signature on their machine. The author reviews the folder before sharing it. The same case can become a regression test after a fix.

## 2. What the current prototype does

The current slice has a command line interface, a versioned case manifest, isolated temporary candidate folders, CSV/JSONL record reduction, JSONL object-key deletion, declared CSV identifier replacement, a bounded failure oracle, an audit report, a local review inventory, and a standalone replay script. It has no AI model. Untouched CSV rows and JSONL lines keep their source representation. An optional pinned requirements file travels with the export for manual installation. The documentation has a local static browser view.

For a general failure, the user must write or provide a reproduction script that reports the selected failure as a distinctive nonzero exit and stderr marker. The differential example supplies a generic comparator and marker, but still requires two transformation scripts that emit a defined result envelope. This up-front work is a critical usability cost to measure. The prototype does not discover which input or assertion matters.

## 3. End to end user workflow

```mermaid
flowchart LR
    A[Observe a repeatable bug] --> B[Create local case manifest and reproducer]
    B --> C[Check baseline matches selected failure]
    C --> D[Try smaller fixture candidates]
    D --> E{Same selected failure?}
    E -- Yes --> F[Keep candidate]
    E -- No --> G[Discard candidate and log outcome]
    F --> H[Try declared fictional values]
    G --> D
    H --> I[Fresh final replay]
    I --> J[Export and review all files]
    J --> K[Recipient runs replay.py]
    K --> L[Use case in bug report or regression test]
```

1. **Capture the failure.** The author creates a small Python script that reads local CSV/JSONL fixtures and exits with a marker unique to the selected bug. A different error should have a different marker. The script may contain SQL using the relevant engine.
2. **Describe the case.** `case.json` lists the script, input names and files, command arguments, expected exit code and stderr pattern, timeout, evaluation budget, and optional columns that can be replaced together. The manifest is deliberately explicit so a reviewer can understand the oracle.
3. **Confirm the starting point.** BugSeed runs the original case in a fresh temporary directory. If the selected failure does not occur, it stops before making an export. This avoids producing a misleading “reproducer.”
4. **Reduce records and keys.** For each CSV or JSONL input, it tries deleting chunks of records. Each candidate runs in a new temporary directory with all other current inputs. It keeps a deletion only when the exact selected signature recurs. A timeout, success, execution error, or different error is rejected. For JSONL, it also tries deleting object keys, including keys nested inside arrays. A final pass alternates individual record and key deletion until neither succeeds or the check budget runs out.
5. **Try fictional replacements.** For each configured group of columns, it maps equal nonempty values to equal deterministic tokens across tables. It runs the reproduction again. A group is accepted only if the selected failure survives. The report lists accepted and rejected groups without printing original values in the console summary.
6. **Recheck and export.** BugSeed runs the final candidate one more time. The output folder contains the reduced inputs, the source reproducer, a copied manifest, an independent `replay.py`, a result report, a local review inventory, and instructions. Existing output folders are not overwritten.
7. **Review and share.** The local inventory points to source-matching cells, value-shape cues, and code lines to inspect. The author still inspects every fixture, literal, script, filename, and dependency implication. They may edit the package and rerun `replay.py`. Only the author decides whether it can be shared.
8. **Replay and fix.** The recipient runs `python replay.py` in the exported folder. A positive result confirms the declared signature in that environment. They can compare broken and fixed software versions, then add the case to a regression suite.

The recipient does not need BugSeed. A successful replay confirms an observed symptom, not a particular root cause or safe disclosure.

## 4. Feature map

| User need / current problem | Prototype behavior | Planned mature behavior | Acceptance evidence |
| --- | --- | --- | --- |
| A vague stack trace cannot be run | Manifest names a script, inputs and selected stderr signature; installed command creates CSV or JSONL differential starters | Guided capture for additional Python, SQL and engine-error classes | A new user can produce a valid case without our help |
| Large data hides the trigger | Chunk deletion over CSV/JSONL records and JSONL object keys, with every candidate executed | Relationship-aware reduction, JSON array/value pruning, optional SQL statement simplification | Same signature on held-out cases with material size reduction |
| A changed input may produce a different failure | Exit code and regex must match; other outcomes rejected | Structured oracles for exceptions, query result mismatch, engine errors and multiple controls | Tests reject wrong-error and false-match cases |
| Real values cannot be casually shared | Configured columns receive equality-preserving tokens when verified; local review inventory shows retained cells and simple cues | Typed replacement strategies, richer review of surviving literals, optional local model proposals | Reviewers can identify residual sensitive material before export |
| A maintainer cannot recreate the environment | Script, data, manifest and replay command travel together | Dependency lock or container recipe, engine version capture, cross-platform replay CI | Fresh-machine replay succeeds using only documented setup |
| The author cannot explain how the result was found | `report.json` logs candidate outcome, row counts and accepted replacements | Search transcript with timing, checks, rejected reasons and reproducibility metadata | A reviewer can audit the chosen fixture and rerun it |
| Setup may cost more than hand reduction | Minimal command line and fictional starter example | Case creation wizard, editor integration and optional agent assist only after core tests | Timed user pilot shows lower handoff effort than alternatives |

The planned final solution is a **local reproduction workbench** with a plugin interface for input formats and oracles. It should create a recipient-ready package, not require a hosted account. Model suggestions may help propose transformations, but execution and human review remain the acceptance gates. The initial release should prioritize deterministic, small data cases. A web interface is optional and should wait for evidence that it improves completion.

## 5. Technical design and contracts

The prototype has five components. `load_case` validates a manifest and reads CSV/JSONL. `observe` copies the reproducer and candidate fixtures to a fresh temporary folder, executes an argument array with a timeout, and classifies its exit. `run_case` performs chunk deletion, JSONL key deletion, and configured CSV replacements under a total check budget. It has an internal callable candidate-observer hook for measured adapter experiments, but the final verification always uses `observe` in a fresh process and the CLI does not enable session reuse. `review.py` inventories what remains. `replay.py` is copied into the export and independently checks the selected signature. The source fixtures are not edited.

The manifest is version 1. Each `inputs` entry has a unique name, sibling path and `format: csv` or `format: jsonl`; JSONL requires one object per line. The command is an argument array containing `{python}`, `{script}`, and a `{input:name}` token for each input. Other literal arguments are passed as written. `failure` has a nonzero `exit_code` and `stderr_regex`. `timeout_seconds` defaults to 5 and is capped at 120. `max_checks` defaults to 200 and must be an integer from 2 to 10,000. `replacements` is an optional list of named CSV column groups with `table.column` references. Optional sibling `files` are copied into candidate runs and exports, and are inventoried for review. An optional `requirements` sibling file is copied into the export but never installed by BugSeed. The [CSV example](../examples/join_fanout/case.json), [JSONL case](../benchmarks/public/duckdb_parquet_json_19366/case.json), and [differential example](../examples/differential/case.json) are executable contracts.

Candidate outcomes are `selected_failure`, `pass`, `different_failure`, `timeout`, or `execution_error`. Only `selected_failure` can be retained. The report records initial and final record counts, number of checks, budget exhaustion, candidate execution mode, narrow `row_minimality_proven` and `json_key_minimality_proven` flags, each replacement decision, and candidate outcomes. Formatted `review.html`, plain-text `review.md` and machine-readable `review.json` inventory exported files, file hashes, CSV columns and JSONL paths with exact source-value matches, simple value-shape cues, and line references in code and manifest. None prints command stderr or record values, since those may contain private data. The exported fixture and script themselves still require direct inspection.

**Trust boundary:** This is a local developer tool that deliberately executes the case script. Temporary folders prevent accidental modification of the provided CSVs but do not restrict filesystem, network, or credentials accessible to the script. It is not safe to run an untrusted reproduction script. The eventual product needs a documented isolation mode and explicit consent before any remote model call. No data leaves this prototype through a product service.

**Privacy boundary:** Equality-preserving substitutions can keep relational structure, values may survive in unlisted columns, and code or filenames may hold secrets. A match against the failure signature says nothing about disclosure safety. A mature review screen should inventory retained values, schema, metadata and code, but should still avoid a “certified anonymous” claim.

## 6. Demo and verification

The fictional `join_fanout` case uses Python's SQLite to sum order amounts after joining customer profiles. One duplicate profile makes a customer order count twice. The reproducer emits `BUGSEED:JOIN_FANOUT` for that behavior and `BUGSEED:MISSING_PROFILE` for an unrelated missing profile. This makes an overly broad “any mismatch” oracle visibly wrong.

The included 10-order, 6-profile fixture reduces to one order and two profiles. Replacing `amount_cents` with a text token removes the overcount and is rejected. Replacing customer identifiers preserves the equality relationship and selected failure. The recipient script checks the final folder without BugSeed. Run the commands in [README.md](../README.md) to inspect this behavior locally.

Thirty-eight tests currently cover the happy path, readable and JSON check/reduce output, wrong failure, wrong signature, tampered replay, budget exhaustion, process-tree timeout/interruption handling, review cues including an empty JSON object, formatted local review without value leakage, atomic export failure/interruption, CSV quote/CRLF fidelity, JSONL preservation/key reduction, copied dependency pins, the final cross-input pass, malformed or colliding manifest paths, differential null/duplicate/schema/error/two-input semantics, strict scaffold output shapes, the selected cross-version outcome contract, custom candidate observation with fresh final verification, runnable no-overwrite CSV/JSONL differential scaffolds that remain invalid until the author creates a difference, three ready fictional examples, and three owner-review cases that check, reduce, review and replay. The one-command owner launcher additionally exercises the complete local check → reduce → replay path in a fresh isolated environment without PowerShell continuation syntax. Fresh isolated environments successfully installed the package, ran all three console commands, produced a starter outside the source tree and produced an independently replayable export. The [five-case benchmark](../benchmarks/BENCHMARK_2026-11-10.md) passes all five. The [public-case comparison](../benchmarks/PUBLIC_CASES.md) found two useful reductions and one scale-dependent case that hit its check budget; `dfshrink` reached the same row counts on three matching single-table cases. The [first differential spike](../experiments/differential_null/result.json) reduced a fictional SQLite before/after disagreement with an author-written oracle; the [differential benchmark](../benchmarks/DIFFERENTIAL_2026-11-11.md) covers three generic classes, one pinned local PySpark proof, one documented Spark 3.5.7→4.2.0 behavior change, and two bounded session-reuse measurements. The [synthetic usability trials](../usability/SYNTHETIC_TRIALS.md) exercise three isolated first uses and three separate return paths; the [adversarial matrix](../usability/EDGE_CASES.md) covers fifteen workflow edges and twelve defects found across implementation, owner use, browser QA and cross-platform CI. These are assistant implementation tests and benchmark results, not evidence that Kishan has used the tool, that private data can be safely shared, or that external users want it.

## 7. Roadmap and decision gates

| Stage | Work | Exit gate |
| --- | --- | --- |
| 0. Current prototype | Local CSV/JSONL reducer, explicit oracle, verified replacements, reviewed export | Demo and automated tests pass on Windows |
| 1. Benchmark | Five general fictional, three generic differential and three public-issue-derived cases exist; `dfshrink` comparison and unsuccessful scale case are documented | Narrow technical benchmark complete; independent-case reach remains unproven |
| 2. Usability | Generic result-mismatch oracle, no-overwrite CSV/JSONL differential scaffolds and private timed pilot protocol exist; broader templates and guided errors remain | Three independent users can author a case and get useful output |
| 3. Coverage | JSONL record/key reduction is implemented; typed replacement, broader JSON/Parquet, dependency capture and fresh-environment replay remain | Demonstrate on held-out cases and Windows/Linux CI |
| 4. Optional agent | Local or opt-in model suggests bounded transformations, each executed before acceptance | Measured benefit over deterministic strategies, with privacy flow reviewed |
| 5. Public pilot | Publish source, examples, contribution guide and issue template; invite permitted real-world cases | Two users return within two weeks, or revise scope from the feedback |

The numerical gates are proposed decision thresholds, not predictions. Compare the tool with existing reducers before claiming differentiation. [Shrink Ray](https://github.com/DRMacIver/shrinkray), [dfshrink](https://pypi.org/project/dfshrink/0.1.0/), and [SQLreduce](https://github.com/credativ/sqlreduce) already cover important parts of this space. If the best result is an upstream contribution, that is a valid outcome.

## 8. Risks and unresolved choices

- Writing the oracle may take longer than manually minimizing a case. Measure author time during pilots.
- A matching marker can hide a different root cause. Require review and use controls or fixed versions where available.
- Row deletion can destroy scale or query-plan dependent bugs. Keep performance cases outside the initial release.
- A replacement can preserve behavior while leaking schema, cardinality or sensitive literals. The export must be inspected.
- A script can have side effects outside temporary input copies. The runner currently trusts user code.
- Package dependencies may be missing on a recipient machine. Capture environment in a later stage.
- Existing reducers may be sufficient. Benchmark against them before investing in a polished interface.

The [product direction](PRODUCT_DIRECTION.md) makes a generic before/after comparator the next bounded experiment. Remaining choices include which public cases to use, whether to adopt an existing reducer, how to express result-mismatch oracles without custom scripts, and whether broader JSON/Parquet or more robust CSV relationships matter most to users. These decisions should follow benchmark evidence rather than feature speculation.
