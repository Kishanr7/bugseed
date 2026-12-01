# v1 completion audit

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

**Audit date:** 12 November 2026. **Current decision:** Product scope is
complete for a private technical v1. Technical acceptance is governed by the
current-head condition at the end of this audit, rather than a historical CI
result. Market validation is not claimed and is not manufactured from
synthetic tests.

## Requirement-by-requirement evidence

| Required outcome | Authoritative evidence | Audit result |
| --- | --- | --- |
| Assess recurring demand | [Market assessment](MARKET_ASSESSMENT.md) separates incident, recipient-handoff and PR/CI loops; human pilot log has zero rows | Assessment complete; demand unvalidated |
| Assess competitive position | Primary project documentation plus the committed `dfshrink` 0.1.2 comparison cover Shrink Ray, dfshrink, Hypothesis, Recce, Spark/DataComPy/Spark Diff and SQLreduce | Complete; no reducer moat claimed |
| Private usable v1 | Clean Python 3.11 installation exercised all three commands under paths with spaces; three ready examples and an empty authoring template exist | Implemented and locally accepted |
| End-to-end workflow | [README](../README.md), [product specification](PRODUCT_SPEC.md), generated `START_HERE.md`, check/reduce output, reviewed export and standalone replay describe both author and recipient paths | Complete for documented CSV/JSONL scope |
| Robust implementation | 38 integration tests, fifteen adversarial workflows, process-tree timeout/interruption cleanup, atomic export and strict wrapper shapes | Locally passing; current-head CI is an acceptance gate |
| Independent benchmarks | Five general fictional cases, three differential classes, three public-issue-derived DuckDB cases, `dfshrink` comparison, same/cross-version Spark proofs and unsuccessful scale case | Complete as technical evidence; not user evidence |
| Readable local browser documentation | Static self-contained hub builds from Markdown/JSON, validates eighteen pages/resources and wraps every table; desktop and 390×844 mobile screenshots were inspected | Complete structurally and visually |
| Strictly private delivery | GitHub reports `PRIVATE`; no release, package, Pages site or collaborator; `bugseed.rar` is untracked and absent from Git history | Complete and must remain invariant |

## Implemented user contract

```text
bugseed-new-differential --example null --out CASE
bugseed-check "CASE/case.json"
bugseed "CASE/case.json" --out "EXPORT"
python "EXPORT/replay.py"
```

The default commands are human-readable; `bugseed-check --json` and `bugseed
--json` preserve machine output. A real author omits `--example`, replaces the
permitted fixture and edits `transform()` in `before.py` and `after.py`.
BugSeed refuses an equal starter, a different failure, a timeout, a malformed
result or an output-shape mismatch.

The export is published atomically only after `report.json`, formatted
`review.html`, plain-text `review.md`, `review.json`, replay and every declared file are written. The recipient does
not install BugSeed, but must install any named dependency, inspect every file
and run replay. A successful replay proves only the selected observable
failure; it is not privacy clearance or root-cause proof.

## V1 scope boundary

The v1 supports trusted deterministic local scripts with CSV/JSONL records,
multi-input row deletion, JSONL object-key deletion, declared CSV replacement
groups, exact selected-failure matching, bounded checks, reviewed export and
standalone replay. The differential starter compares ordered schema and a
duplicate-sensitive unordered bag of output rows.

It deliberately does not promise Parquet, warehouse/dbt integration, arbitrary
Spark session reuse, nondeterministic/performance failures, automatic lineage,
privacy anonymization, sandboxing, cloud execution, an AI oracle, or a hosted
service. Schema-changing starter transforms require a custom wrapper.

## Evidence boundary and next decision

The six synthetic first/repeat workflows and fifteen adversarial cases are
assistant-authored QA. They do not represent independent people or return use.
`pilot/attempt-log.csv` remains header-only. Independent authoring and repeat
team use are the next **market-validation** phase, not missing technical v1
features. Starting it requires Kishan to authorize a permitted sharing and
participant path.

Because current competitors already cover generic shrinking, property-test
shrinking and warehouse PR review, broad feature work should stop here. Continue
the product only if independent participants value BugSeed's portable
multi-input reviewed handoff and choose it again for a separate case. Otherwise
contribute the useful atomic export/review or multi-input ideas upstream.

The [viability scorecard](VIABILITY_SCORECARD.md) records the full advantages,
disadvantages, competitor-by-job comparison and kill/continue rules so future
work cannot quietly redefine weak evidence as product success.

## Final acceptance condition

Accept the private v1 when the current commit—not merely the prior baseline—has
passed the private Windows and Ubuntu workflow, GitHub still reports private
visibility, local `main` equals `origin/main`, the human pilot log is still
empty, and the only untracked item remains the user-owned `bugseed.rar`.
