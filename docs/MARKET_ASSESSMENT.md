# BugSeed: demand, repeat use, and the decision to build

**Assessment date:** 11 November 2026. **Evidence level:** Problem evidence and local technical tests; no independent users, retention data, or revenue. This is an assessment of a private prototype, not a measured probability of commercial success. The later [product direction](PRODUCT_DIRECTION.md) evaluates a differential debugger as the lead bet.

## The honest answer

BugSeed is unlikely to be a daily app for an individual. Most engineers do not minimize a failing data fixture every day. The likely repeat unit is a **team** that investigates data incidents, files upstream engine issues, supports customer integrations, or maintains data libraries. A useful outcome could be a recurring developer tool used during incidents and in CI, rather than a consumer habit or a viral one-time demo.

There is demonstrable friction: in [DuckDB issue 19366](https://github.com/duckdb/duckdb/issues/19366), a reporter initially could not share a confidential Parquet file and a maintainer could not proceed without a reproducer; the reporter later produced a small fictional example. [Polars issue 18739](https://github.com/pola-rs/polars/issues/18739) records a reporter unable to share the Parquet input and unable to synthesize a reproducer. In [pandas issue 25571](https://github.com/pandas-dev/pandas/issues/25571), a maintainer asked for a minimal case while the reporter could not share large data. These examples establish a real workflow problem. They do **not** show its frequency in the market, willingness to install BugSeed, or that the current CSV/JSONL tool would solve those particular cases.

Our prototype has five successful fictional cases, three issue-derived DuckDB cases that replay (two shrink materially), one fictional differential spike, and no external pilots. No credible numerical “success ratio” follows from that. The ratios to measure next are **useful handoffs per attempted real case** and **repeat team use**.

## Who would use it, where, and how often?

| User | Trigger in their work | What they would do with BugSeed | Likely frequency | Current fit |
| --- | --- | --- | --- | --- |
| Data platform or analytics engineer | A CSV/SQL/Python pipeline fails only on a production-like input | Run a trusted reproducer locally, reduce rows, inspect values, attach a runnable package to a ticket | Episodic per person; potentially weekly across a busy team | Best fit when a deterministic CSV fixture can be created |
| Maintainer of a data library or engine | Incoming report has a giant or unavailable dataset | Ask reporter for a replay package; use it as a regression test | Recurring across maintainer queue | Recipient replay is useful; author setup is still demanding |
| Consultant or integration engineer | A client's private records expose a vendor bug | Create a small permitted case for support or internal escalation | Episodic, tied to projects | Review workflow matters; current substitutions are not privacy protection |
| CI owner | A deterministic data test fails on a captured fixture | Save a minimized artifact for triage | Could be frequent on an active test suite | Requires integration and a stronger oracle; not implemented |
| General consumer | Ordinary daily tasks | No clear job for this tool | Essentially none | Not a consumer product |

The current narrow customer is a Python data engineer who can already reproduce a CSV/JSONL-backed failure and needs a smaller, inspectable handoff. The proposed differential direction would target developers reviewing changed transformations. BugSeed's generic differential example supplies the comparison marker, but the author must still provide two transformation scripts with the result contract. If setup takes longer than manual work, users may leave. This setup cost is the main product risk.

## Competition and the reason to exist

[Shrink Ray](https://github.com/DRMacIver/shrinkray) is a capable multi-format reducer with generic and format-aware passes, including JSON and optional local-model suggestions. [dfshrink](https://pypi.org/project/dfshrink/) handles Polars DataFrames and explicitly reports single-row minimality. [SQLreduce](https://github.com/credativ/sqlreduce) focuses on reducing SQL queries. BugSeed's reduction algorithm is not novel. Our isolated `dfshrink` comparison reached the same row counts on three matching single-table fictional cases; that is not a competitive win.

The plausible differentiator is the *handoff*: multiple CSV/JSONL inputs, a selected-failure check, verified transformation proposals, a standalone replay folder, and an explicit inventory of information left inside the export. This is a hypothesis. A real user may prefer a mature reducer plus a few shell commands. If tests show that, contributing handoff features upstream may be a better open-source outcome than maintaining a separate product.

## A scope that could grow

1. **Private base:** dependable CSV/JSONL cases, explicit oracle, cross-input record checks, JSONL key checks, review inventory, replay package, documentation and known limitations. It solves one narrow handoff.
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

Keep the credible private BugSeed handoff as the engine and test the differential workflow with a bounded local build. Invite external evaluation only when Kishan decides the repository may leave this workspace. Do not invest in a broad AI agent, hosted service, or consumer app on the current evidence. If repeat use fails after real pilots, stop expanding BugSeed and either contribute the useful pieces upstream or choose a product with a more frequent job.
