# BugSeed: demand, repeat use, and the decision to build

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

**Assessment date:** 12 November 2026. **Evidence level:** Problem evidence, public competitor documentation and local technical/usability simulations; no independent users, retention data or revenue. This is an assessment of a private prototype, not a measured probability of commercial success. The [product direction](PRODUCT_DIRECTION.md) evaluates a differential debugger as the lead bet.

## The honest answer

BugSeed is unlikely to be a daily app for an individual. Most engineers do not minimize a failing data fixture every day. The likely repeat unit is a **team** that investigates data incidents, files upstream engine issues, supports customer integrations, or maintains data libraries. A useful outcome could be a recurring developer tool used during incidents and in CI, rather than a consumer habit or a viral one-time demo.

There is demonstrable friction: in [DuckDB issue 19366](https://github.com/duckdb/duckdb/issues/19366), a reporter initially could not share a confidential Parquet file and a maintainer could not proceed without a reproducer; the reporter later produced a small fictional example. [Polars issue 18739](https://github.com/pola-rs/polars/issues/18739) records a reporter unable to share the Parquet input and unable to synthesize a reproducer. In [pandas issue 25571](https://github.com/pandas-dev/pandas/issues/25571), a maintainer asked for a minimal case while the reporter could not share large data. These examples establish a real workflow problem. They do **not** show its frequency in the market, willingness to install BugSeed, or that the current CSV/JSONL tool would solve those particular cases.

Our prototype has five successful fictional reducer cases, three issue-derived DuckDB cases that replay (two shrink materially), three generic differential classes, two narrow Spark proofs, six synthetic first/repeat workflows, fifteen adversarial workflows and no external pilots. The larger test count improves engineering confidence, not demand confidence. No credible numerical “success ratio” follows from it. The ratios to measure next are **useful handoffs per attempted independent case**, **authoring time versus the user's normal method**, and **separate incidents chosen for repeat use**.

## Who would use it, where, and how often?

| User | Trigger in their work | What they would do with BugSeed | Likely frequency | Current fit |
| --- | --- | --- | --- | --- |
| Data platform or analytics engineer | A CSV/SQL/Python pipeline fails only on a production-like input | Run a trusted reproducer locally, reduce rows, inspect values, attach a runnable package to a ticket | Episodic per person; potentially weekly across a busy team | Best fit when a deterministic CSV fixture can be created |
| Maintainer of a data library or engine | Incoming report has a giant or unavailable dataset | Ask reporter for a replay package; use it as a regression test | Recurring across maintainer queue | Recipient replay is useful; author setup is still demanding |
| Consultant or integration engineer | A client's private records expose a vendor bug | Create a small permitted case for support or internal escalation | Episodic, tied to projects | Review workflow matters; current substitutions are not privacy protection |
| CI owner | A deterministic data test fails on a captured fixture | Save a minimized artifact for triage | Could be frequent on an active test suite | Requires integration and a stronger oracle; not implemented |
| General consumer | Ordinary daily tasks | No clear job for this tool | Essentially none | Not a consumer product |

The current narrow customer is a Python data engineer who can already reproduce a CSV/JSONL-backed failure and needs a smaller, inspectable handoff. The proposed differential direction would target developers reviewing changed transformations. BugSeed's generic differential example supplies the comparison marker, but the author must still provide two transformation scripts with the result contract. If setup takes longer than manual work, users may leave. This setup cost is the main product risk.

### The recurring-use ladder

The product does not become recurring merely because the same synthetic author can run a second template. There are three materially different loops:

1. **Incident loop — available now, naturally episodic.** An engineer uses BugSeed only after a deterministic data-dependent failure exists. This can recur across a platform team even if each engineer uses it rarely. The team, not the individual, is the retention unit.
2. **Regression-handoff loop — plausible but unvalidated.** A maintainer or integration team asks for the same replay package on multiple tickets. Repeat value comes from a stable recipient contract and review safety, not from the reducer algorithm.
3. **PR/CI loop — frequent but unimplemented and crowded.** Automatic before/after checks on every relevant change could create weekly or daily use. It also moves BugSeed directly against mature testing and data-review workflows and requires dependable environment capture, lineage and CI integration that v1 does not provide.

The first loop justifies a useful open-source utility. Only evidence for the second or third loop would justify a broader standalone product.

## Competition and the reason to exist

[Shrink Ray](https://github.com/DRMacIver/shrinkray) is a capable multi-format reducer with generic and format-aware passes, including JSON and optional local-model suggestions. [`dfshrink` 0.1.2](https://pypi.org/project/dfshrink/) is now more than a row-deletion comparator: its official package documents Polars validator adapters, explicit minimality, regression-code/Markdown rendering, CI assertion support, numeric value shrinking and diagnostics. It remains deliberately Polars-only, but it already owns much of the “failed data check to minimal regression case” story. [SQLreduce](https://github.com/credativ/sqlreduce) focuses on reducing SQL queries. BugSeed's reduction algorithm is not novel. Our isolated `dfshrink` comparison reached the same row counts on three matching single-table fictional cases; that is not a competitive win.

[Hypothesis](https://hypothesis.readthedocs.io/en/latest/) already generates, shrinks and replays property-test failures, including a final rerun to check the minimal case for flakiness. It is the stronger choice when the team can express input generation and the property up front. [Recce](https://docs.reccehq.com/) now positions automated data review directly in the pull-request loop, with schema/data diffs, impact analysis, CI execution and review history for dbt/warehouse teams. BugSeed should not claim the general “data PR review” category.

The remaining plausible differentiator is narrower: a **portable, reviewed, multi-input reproduction package for a captured local failure or before/after difference**, independent of Polars, a warehouse account or a property-based generator. That combines an explicit selected-failure check, verified transformation proposals, standalone replay and an inventory of information left inside the export. It is a hypothesis, not a moat. A real user may prefer `dfshrink`, Hypothesis, Recce, Shrink Ray or a few shell commands. If tests show that, contributing the handoff/review pieces upstream is a better open-source outcome than maintaining a separate product.

| Job | Strong existing option | BugSeed position now | Investment implication |
| --- | --- | --- | --- |
| Minimize a Polars validation failure | `dfshrink` | Broader file/process contract, weaker native DataFrame ergonomics | Do not compete on row shrinking alone |
| Generate and shrink property-test inputs | Hypothesis | Starts from captured fixtures instead of strategies | Integrate conceptually; do not rebuild property testing |
| Review dbt/warehouse changes on every PR | Recce and warehouse-native diff tools | No warehouse/lineage/PR automation | Do not enter this category before independent pull |
| Reduce arbitrary test files | Shrink Ray and format-specific reducers | Windows-local CSV/JSONL workflow plus review/export | Handoff may differentiate; reducer breadth does not |
| Package a private multi-input failure for a recipient | Usually bespoke scripts and ticket attachments | Best current fit, with mandatory human review | Pilot this exact job before adding formats or agents |

## A scope that could grow

1. **Private base:** dependable CSV/JSONL cases, explicit oracle, cross-input record checks, JSONL key checks, atomic reviewed export, replay package, documentation and known limitations. It solves one narrow handoff.
2. **Conditional lead direction:** a before/after transformation workflow on the same reducer, with explicit comparison and a regression package. The [product decision](PRODUCT_DIRECTION.md) states the proof gates. Parquet and broader JSON handling remain unbuilt.
3. **Workflow integration:** a GitHub issue attachment recipe, CI artifact action, or local editor command. Measure whether these shorten time from failure to useful report.
4. **Optional agent assistance:** propose a witness script or transformations locally, then run every proposal against the selected oracle. An agent must not silently send private fixtures to a service or certify that output is safe.
5. **Team feedback loop:** turn accepted repro packages into permanent regression tests and link them to fixed-version controls. This is the strongest route to repeat use.

Expansion is plausible as a developer workflow; it is not a reason to build all formats and integrations now. The next capability should follow the failures users actually bring.

## Validation gates before calling it successful

These are proposed decision thresholds, not predictions or completed user work.

| Gate | How to measure | Continue if | Rethink if |
| --- | --- | --- | --- |
| Time to first useful export | Three independent engineers attempt their own permitted cases; record setup time and blockers | At least two produce a replay package without our hands-on help | The oracle/manifest burden exceeds manual work |
| Technical reach | Ten independently sourced, deterministic data cases with an applicable input format; record all failures | At least eight preserve the selected failure; report how many materially shrink | Success depends on authored toy fixtures or only narrow error messages |
| Handoff quality | Recipient runs exported case in a fresh environment, then reviews it | Recipients can reproduce and identify required setup; no unsafe sharing occurs | Missing dependency/context or residual data makes packages unusable |
| Repeat use | Follow three pilot teams for several weeks after first successful case | At least two choose it again on a separate incident or CI failure | Users try it once for novelty and revert to existing tools |

The current benchmarks do **not** satisfy these gates. One issue-derived case stayed at 20,501 rows after a 50-check budget, illustrating a scale-dependent limitation. That sampling report was closed as intended behavior, so a replay is not proof of an engine bug. Two other issue-derived cases shrink to one record, but neither is a user-authored pilot. Fresh-process Spark proofs took 51.302 and 74.644 seconds for seven checks; bounded persistent-worker experiments reduced the observations to 23.541 and 30.962 seconds while retaining fresh final replay. Those are two tiny authored cases, not a general performance or state-reset claim. The [private pilot protocol](PILOT_GUIDE.md) is prepared but has no participants or result rows.

## Decision now

Keep the credible private BugSeed handoff and differential workflow as a **pilotable utility**, not a presumed standalone platform. The competitive refresh lowers the case for broad feature investment: row shrinking, CI repros and PR data review all have credible incumbents. The next product decision must come from whether independent engineers value BugSeed's portable multi-input reviewed handoff enough to author it and return with another case.

Invite external evaluation only when Kishan decides the repository may leave this workspace. Do not invest in a broad AI agent, hosted service, warehouse integration or consumer app on the current evidence. If the handoff is not materially better than `dfshrink`/Hypothesis/Recce/bespoke tests for the participant's job, stop expanding BugSeed and contribute the atomic export/review or multi-input pieces upstream.

The full benefit/risk comparison and falsifiable stop rules are in the [viability scorecard](VIABILITY_SCORECARD.md).
