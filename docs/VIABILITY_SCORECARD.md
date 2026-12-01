# Should BugSeed exist? Advantages, disadvantages and kill criteria

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

**Decision date:** 12 November 2026. **Verdict:** BugSeed has earned a small
private pilot as a portable reproduction-handoff utility. It has not earned a
broad platform build, a success probability, or a claim that people will return.
This document is deliberately designed to defeat sunk-cost thinking.

## The one job that is genuinely credible

> A deterministic data failure or before/after behavior difference depends on
> a large or sensitive local fixture. An engineer needs to give a permitted,
> smaller, runnable case to a teammate, maintainer or vendor without handing
> over the original input.

BugSeed repeatedly runs trusted local code while removing records and supported
structure. It accepts a candidate only when the exact selected observable still
occurs, then publishes an atomic folder with standalone replay and a review
inventory. That is more useful than “here is the row I think is bad” when the
failure depends on multiple rows, joins, nulls, duplicates or engine behavior.

The job is real—the linked public issues in the [market assessment](MARKET_ASSESSMENT.md)
show maintainers blocked by unshareable or oversized inputs—but its frequency,
setup cost and willingness to adopt BugSeed remain unmeasured.

## Where BugSeed is better

| Advantage | Why it can matter | Strength of evidence |
| --- | --- | --- |
| Black-box process contract | Works around a trusted local script instead of requiring a Polars, warehouse or property-testing API | Implemented across Python, SQLite, DuckDB and two narrow Spark proofs |
| Multiple related inputs | Can reduce two CSV/JSONL inputs while preserving relationships observed by the oracle | Join fanout examples and cross-input final-pass tests pass |
| Exact selected failure | Exit code plus marker separates the intended bug from a different crash, pass or timeout | Regression tests cover wrong marker, different failure, timeout and final fresh verification |
| Portable recipient folder | Recipient runs `replay.py` without installing BugSeed | Fresh isolated installs and exported replay pass |
| Review before disclosure | Inventory navigates retained files, schema/paths, source matches and code cues without printing cell values into the report | Implemented; still not privacy certification |
| Atomic handoff | A late review/write failure or Ctrl+C does not leave a partial folder that looks shareable | Adversarial failure/interruption cases pass |
| Captured before/after differences | Duplicate-sensitive bag comparison and ordered schema distinguish changes in existing fixtures | Three differential classes plus same/cross-version Spark proofs pass |
| Local and account-free | No hosted fixture, model call, telemetry, warehouse login or recipient account | True for current CLI and static docs |

These advantages form a workflow package. None is a durable algorithmic moat.
Several could be upstream contributions to a stronger existing reducer.

## Where BugSeed is worse

| Disadvantage | Consequence | Stronger alternative or mitigation |
| --- | --- | --- |
| User must author a deterministic oracle or two wrappers | Setup may cost more than manual minimization; incorrect markers can preserve the wrong cause | Existing test/validator with `dfshrink`; generated strategies with Hypothesis; measure author time |
| CSV/JSONL-first | Parquet, warehouse tables, Arrow objects and production job graphs need manual adapters/materialization | `dfshrink` for Polars; Recce/warehouse tools for dbt/SQL review |
| Episodic individual trigger | Most engineers will not use it daily, weakening habit and word of mouth | Treat the platform/support team as the retention unit; do not call it a consumer app |
| Repeated process startup | Spark examples took tens of seconds for seven checks; larger or expensive jobs can be impractical | Framework-native shrinker, persistent adapter with a proven reset contract, or no reduction |
| No sandbox | A trusted script can read or change the host outside temporary fixture copies | Run only permitted trusted code in an isolated environment |
| No privacy guarantee | Residual values, structure, code, paths and business facts can remain | Mandatory human review; never label an export anonymous or safe automatically |
| No root-cause inference | A minimal observable can still represent a different causal bug | Repaired/fixed-version controls and recipient judgment |
| Weak schema-changing starter | Ready templates require output keys to match input fields; schema changes need a custom wrapper | Keep explicit rather than silently ignoring fields |
| No environment capture | Recipient may lack Python packages, engine versions or Java | Named requirements are copied; full lock/container capture is future work only if pilots demand it |
| No distribution or community evidence | Private repo has no users, stars, contributors, issue traffic or organic discovery | A permitted pilot must precede any public launch plan |

## Competitive reality

| Existing tool/category | What it already does better | The only remaining BugSeed angle |
| --- | --- | --- |
| `dfshrink` 0.1.2 | Polars-native row/value shrinking, validator adapters, minimality, code/Markdown repros and CI assertions | Multi-input black-box process replay plus disclosure review |
| Hypothesis | Generates and shrinks structured failing examples, stores/replays failures and checks the minimal case again | Starts from a captured fixture when a strategy does not exist |
| Shrink Ray | Broader generic and format-aware file reduction | Windows-local reviewed handoff and multiple declared input files |
| Recce and warehouse diff tools | Repeated PR/CI data review, lineage, warehouse integration and team workflow | Small local counterexample package, not general PR review |
| Spark/DataComPy/Spark Diff | Native DataFrame equality/diff semantics | Reduce the *input* that retains one selected difference |
| Bespoke script/manual deletion | Zero new dependency and complete local flexibility | Repeatable checks, bounded search, atomic packaging and review navigation |

The competitive position is therefore **complementary and narrow**, not a new
category. If participants do not specifically value multi-input replay and
reviewed handoff, BugSeed should not remain a standalone project.

## Usefulness scorecard

| Dimension | Current rating | Evidence-based reading |
| --- | --- | --- |
| Problem reality | Green | Multiple public reports show reproduction blocked by large/private input |
| Technical feasibility | Green for narrow v1 | Local tests, public-derived fixtures and replay packages pass |
| First-run clarity | Amber | Synthetic paths improved it and found defects; no independent author yet |
| Recurring individual use | Red | Trigger is incident-driven, not daily |
| Recurring team use | Amber | Plausible across a support/platform queue; no return behavior measured |
| Differentiation | Amber-red | Handoff/review is distinct; reduction and PR review are crowded |
| Switching cost | Red | Oracle/wrapper and dependency setup are substantial |
| Privacy safety | Amber-red | Local workflow and review reduce risk; they do not certify disclosure |
| Performance reach | Red outside small deterministic cases | Fresh-process engine startup dominates Spark examples |
| Open-source/career signal | Amber-green | Robust engineering and an honest benchmark story are demonstrable; virality is not |
| Market validation | Red | Zero independent people, zero behavioral repeats, zero distribution data |

The overall verdict is **pilot, do not scale**. A red market-validation row is
not repaired by adding more unit tests.

## Continue criteria

Proceed beyond private v1 only if observed, permitted evidence shows:

1. At least two of three independent authors create a useful replay package in
   60 minutes without anyone editing their oracle.
2. The median end-to-end effort is no worse than a comparable normal method,
   or recipients judge the package materially more useful despite modest extra
   author time.
3. At least two completed attempts specifically cite multi-input replay,
   recipient portability or review inventory as value—not merely “automatic
   row deletion.”
4. At least one team voluntarily returns with a separate case within four
   weeks, and the recipient can replay it in a fresh permitted environment.
5. The dominant blockers are fixable workflow gaps, not “I already use
   dfshrink/Hypothesis/Recce” or “writing the oracle is harder than debugging.”

## Kill or upstream criteria

Stop standalone product expansion if any of these patterns appears after the
minimum pilot:

- fewer than two of three independent authors finish without hands-on oracle edits;
- the oracle/wrapper is the dominant cost and the export is not materially more useful;
- nobody returns with a separate case in four weeks;
- participants' existing tools already produce an adequate regression artifact;
- value depends on adding a warehouse, cloud agent, broad Spark platform or
  privacy promise before the narrow handoff is useful; or
- real cases are mainly intermittent, performance/scale-dependent or unsafe to
  copy, which contradicts the current reducer contract.

If the reducer is useful but the standalone product is not, contribute the
atomic export, multi-input orchestration or review-inventory ideas upstream.
That is a successful engineering outcome, not a reason to keep a weak product alive.

## Career and open-source breakout potential

BugSeed is unlikely to spread through nostalgia, entertainment or consumer
sharing. Its breakout path, if any, is a sharp engineering story: a public data
bug reduced from an intimidating fixture to one reviewed replay package, with
reproducible benchmarks and candid failure cases. That can signal excellent
data-infrastructure, testing and product judgment even if the user base remains
niche.

The wrong strategy is to inflate it into an “AI data agent.” The credible story
is smaller: we found a real handoff failure, built the reducer safely, compared
it with strong alternatives, documented where it loses, and stopped or doubled
down based on observed repeat use.
