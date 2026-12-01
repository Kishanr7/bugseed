# v1 status and handoff

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

**As of 12 November 2026:** BugSeed is a technically usable private local v1 and a conditionally promising Differential Pipeline Debugger experiment. It is not market-validated, not published, and not proven safe for arbitrary private data.

## What someone can do today

1. Install the repository in an isolated Python 3.11+ environment.
2. Learn the flow with `bugseed-new-differential --example null --out CASE_FOLDER`; `duplicates` and `filter` are also available. Omit `--example` to author a case, using CSV by default or `--format jsonl`.
3. Replace the fictional fixture and edit the two transformation wrappers.
4. Run the generated comparator, then `bugseed-check CASE_FOLDER/case.json` to validate the selected baseline once.
5. Run `bugseed CASE_FOLDER/case.json --out NEW_EXPORT` to reduce records and supported JSON object keys.
6. Open the formatted `review.html`, then inspect every exported file and dependency implication. Plain-text `review.md` and machine-readable `review.json` remain available.
7. Run `python replay.py` in the export and hand the ordinary folder to a permitted recipient.

The recipient does not need BugSeed. The workflow remains local and has no product service, analytics, account, model call or hosted upload.

## Acceptance matrix

| Area | Current evidence | Status |
| --- | --- | --- |
| Local reduction | CSV/JSONL records, JSONL object keys, multi-input final pass, selected marker and bounded checks | Implemented |
| Difference semantics | Exact ordered schema, duplicate-sensitive unordered rows, null/value distinction, selected engine-error envelope | Implemented for documented contracts |
| Recipient handoff | Standalone replay, report, dependency note and value-free review navigation | Implemented; human review mandatory |
| Author setup | Ready fictional examples, empty CSV/JSONL starter, readable check/reduce output and baseline-only check | Synthetic paths pass; independent human usability unmeasured |
| Spark feasibility | Same-version function case and documented 3.5.7→4.2.0 ANSI-default case | Two narrow authored proofs |
| Spark candidate cost | Persistent workers reduced two single observations while retaining fresh final replay | Internal experiment; no general reset guarantee |
| Independent technical cases | Three public-issue-derived DuckDB fixtures, two materially reduced | Adapted evidence, not reporter/user cases |
| Cross-platform core | The private workflow runs integration, installed-command, usability, adversarial and documentation checks on Windows and Ubuntu | Enforced gate; final acceptance always requires the current head to pass |
| Privacy | Source-value review cues, no hosted data path, contribution/issue safeguards | Risk reduced, never certified anonymous |
| Independent authoring | Timed protocol and empty de-identified log | Not run; zero people; synthetic trials are not substitutes |
| Repeat use | Three synthetic return paths pass; real return requires a person choosing a later case | No behavioral evidence |
| Public open source release | MIT license and contribution/security files prepared | Not authorized; repository remains private |

## Measured technical evidence

- 38 integration tests pass locally; private Windows/Ubuntu CI must pass this revision before acceptance.
- Three assistant-authored first-use and three different repeat-use workflows pass mechanically.
- Fifteen adversarial workflow cases pass. Implementation, evidence, owner use, browser QA and cross-platform CI found twelve defects in setup guidance, review generation/presentation, export atomicity/interruption, transform shape validation, timeout cleanup, path-safe guidance, responsive tables, deterministic result files and canonical Windows path verification; each is fixed and documented.
- Five fictional general cases replay their intended witness.
- Three generic differential classes reduce and replay: null aggregate, join fanout and duplicate output.
- Public-issue-derived DuckDB cases include two useful reductions and one scale-dependent case that exhausted its budget.
- Same-version PySpark fresh-process observation: 3→1 rows, seven checks, 51.302 seconds.
- Cross-version Spark fresh-process observation: 3→1 rows, seven checks, 74.644 seconds.
- Persistent-worker observations retained the same results in 23.541 and 30.962 seconds, including fresh final verification; these are not statistical speed claims.

All fixtures and technical measurements above were prepared and run by the assistant. They are not Kishan-completed work, external adoption, or career outcome evidence.

## Known stop signs

- Do not run untrusted scripts. Temporary directories are not a sandbox.
- Do not share an export because the failure still reproduces. Review every file first.
- Do not use the current reducer for intermittent, networked, destructive, performance-only or production-scale cases.
- Do not expose persistent session reuse in the public CLI until adapter state-reset rules cover configuration, temporary views, UDFs and external effects.
- Do not claim success ratio, user demand or repeat use from authored benchmarks.
- Do not publish the repository, releases, packages, Pages, results or pilot materials without Kishan's later explicit instruction.

## Honest product decision

Continue only as a bounded private Differential Pipeline Debugger pilot. The technical engine is credible enough to test with independent authors. The market case is still conditional because a developer may spend more time wrapping transformations and defining the oracle than they save by reduction.

The next decision-changing evidence is three independent, permitted timed attempts using the [private pilot protocol](PILOT_GUIDE.md), followed by at least one genuinely separate repeat use. The [synthetic usability trials](../usability/SYNTHETIC_TRIALS.md) and [edge-case report](../usability/EDGE_CASES.md) make that test safer to begin but do not satisfy it. Until Kishan authorizes repository sharing or participant outreach, the human log must remain empty and no adoption claim is allowed.
