# Product direction and credit investment decision

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

**12 November 2026 · private working decision.** This responds to Kishan's pasted combined assessment and the later competitor refresh. The pasted text is a proposal to evaluate, not proof of demand or a requirement to publish. The linked “Tech Ideas That Could Break Out Beyond BugSeed.pdf” was named in that text but was not supplied here, so its contents were not treated as evidence. No external user has tried any candidate.

## Decision

**Investigate a Differential Pipeline Debugger as the lead product direction, using BugSeed as its reduction and reviewed-export engine.** Keep one private repository and one measured product experiment. Do not build three parallel products. This is a conditional investment decision, not a declaration that the idea will succeed.

The pitch to test is: **“When a data transformation changes, find a small input that reproduces the output difference and give a teammate a runnable regression case.”** Transformation changes can happen in refactors, migrations and pull requests, which offers a stronger route to repeat use than the current incident-only BugSeed workflow. Whether teams will actually run this on ordinary changes is unverified. A discrepancy is evidence of changed behavior, not proof that either version is wrong. Agreement on a tested fixture is not proof of universal equivalence.

The current private BugSeed remains useful for one-sided failures. A differential case is a new *oracle and authoring workflow* on the same reducer, not a separate codebase or an AI agent.

## What the existing tools already cover

- [BigSift's Spark research and code](https://github.com/UCLA-SEAL/BigSift) combines data provenance and delta debugging to find a small Spark input that reproduces an oracle failure. The minimization idea, including Spark application, is not new. A practical product must win on setup, reliability, supported workflows and shareable output.
- [Hypothesis](https://hypothesis.readthedocs.io/en/latest/) generates and shrinks failing examples when developers express the input strategy and property. It is a strong alternative for new generated tests; the proposed workflow begins with a captured failing fixture across data transformations. We must compare author effort, not claim Hypothesis cannot do differential testing.
- [`dfshrink` 0.1.2](https://pypi.org/project/dfshrink/) already turns Polars validator failures into minimal rows and regression-ready code/Markdown, exposes minimality, supports common validation libraries and documents CI use. BugSeed matched its row counts on three comparable fictional cases but did not win on reduction. BugSeed must prove value in multi-input process replay and reviewed recipient handoff, not market itself as the superior DataFrame shrinker.
- [Spark's `assertDataFrameEqual`](https://spark.apache.org/docs/3.5.6/api/python/reference/api/pyspark.testing.assertDataFrameEqual.html), [DataComPy's Spark comparison](https://capitalone.github.io/datacompy/api/datacompy.html), and [Spark Diff](https://github.com/g-research/spark-extension/blob/master/DIFF.md) already detect differences. The incremental job would be turning a detected difference into a smaller, reproducible *input* and reviewed regression fixture. Some existing tools may be composable enough to eliminate the need for a new product.
- [Recce](https://docs.reccehq.com/) already automates schema/data diffs, impact analysis and review in dbt pull requests with local and hosted paths. BugSeed's differential experiment is a local captured-fixture reducer, not a general data-review agent or warehouse PR platform.
- [dbt unit tests](https://docs.getdbt.com/reference/resource-properties/unit-tests) need explicit inputs for model references and sources. A failed data test does not hand us the upstream records needed for a faithful unit test. Do not promise automatic dbt fixture generation until lineage and input extraction work.

## Ranked options

| Candidate | Repeat-use path | Initial demonstration | Existing overlap | Cost and uncertainty | Decision |
| --- | --- | --- | --- | --- | --- |
| Differential Pipeline Debugger | Refactors, migrations, release review, perhaps CI | Small before/after input that reproduces changed output | BigSift, Hypothesis and comparison libraries | Spark startup cost, deterministic comparison, fixture setup, multi-table relationships | **One bounded private experiment now** |
| BugSeed's current incident handoff | Data incidents and maintainer tickets | Reduced replay package | Shrink Ray, dfshrink and other reducers | Episodic per engineer; manual oracle setup | **Retain as engine and fallback use case** |
| BackfillGuard | Historical reruns and release controls | Detect a changed historical result before overwrite | [SQLMesh restatement plans](https://sqlmesh.readthedocs.io/en/stable/concepts/plans/) and [Recce data review](https://docs.reccehq.com/) already address adjacent workflows | Warehouse permissions, high trust, broad integration surface | **Do not implement yet; revisit after interviews** |
| Spark Regression CI | Repeated performance checks on pull requests | Before/after runtime and resource budget | [AWS Glue observability](https://docs.aws.amazon.com/glue/latest/dg/monitor-observability.html) covers skew, throughput and resources; other benchmarks exist | Noisy timings, cluster cost and configuration drift | **Hold as a separate future bet** |

The pasted proposal's “high” or “medium-high” adoption labels are judgments, not measured probabilities. So are the rankings above. No spending or career outcome can be predicted from the available evidence.

## What the private spike established

The [fictional SQLite differential case](../experiments/differential_null/run.py) compares an original aggregation with a refactored aggregation on the same five-row CSV. The current BugSeed reducer retained one null-valued row in seven checks. On that row the original returns `0` and the refactor returns `NULL`; the exported standalone replay reproduces the selected mismatch. The [result](../experiments/differential_null/result.json) is an implementation feasibility check, not a user pilot. That first spike required the author to write both transformations, comparison code and marker manually. A subsequent [generic local runner](../examples/differential/README.md) removed the custom comparator/marker step for this example and added explicit schema, null and duplicate-row semantics. The installed `bugseed-new-differential` command now creates a no-overwrite runnable starter around that contract. It still requires the participant to author the transformation logic and selected difference.

A controlled [PySpark 4.2 proof](../benchmarks/DIFFERENTIAL_2026-11-11.md#local-pyspark-proof-and-cost) used explicit schemas and settings. Three source rows reduced to one in seven checks and 51.302 seconds on one Windows run; replay and a repaired-input control passed. A second [documented upgrade proof](../benchmarks/DIFFERENTIAL_2026-11-11.md#documented-spark-upgrade-proof) compared the default ANSI behavior in Spark 3.5.7 and 4.2.0. It reduced three rows to one in seven checks and 74.644 seconds, replayed from separate environments and rejected infrastructure failures as semantic differences. Bounded persistent-worker experiments retained the same results in 23.541 and 30.962 seconds respectively, both including fresh final replay; the same-version adapter also passed a null→repaired→null result-reset control. These establish narrow local feasibility and show startup amortization is possible, but do not establish a safe general reset protocol, production compatibility or user value.

This exposes the key adoption risk more clearly: the reducer works once a correct oracle exists, but writing that oracle may cost more than the tool saves. The next experiment must reduce author setup, not merely add more reduction passes.

## Proposed end-to-end product workflow

1. Developer supplies two side-effect-free transformation entry points, explicit input schemas and a small permitted fixture. Pin engine and dependency versions.
2. Tool runs both against the same inputs in a fresh local environment. It compares schema, row multiplicity and values. Ordering and numeric tolerance are explicit options; it never silently drops duplicates or coerces nulls.
3. If outputs differ, tool records a compact difference without calling either version “correct.” If either run crashes or times out, classify that separately from output disagreement.
4. BugSeed's reducer removes input records, and later safe values, while rerunning both transformations. A candidate is retained only if the selected difference still appears. A budget limits repeated jobs; the report distinguishes completed minimality checks from budget exhaustion.
5. The tool exports both transformations or references, the reduced inputs, schema/configuration, a pytest replay, output difference and review inventory. The author checks every exported file before sharing.
6. Recipient replays in a fresh environment and uses the case in a regression test after deciding which behavior is intended. CI integration is optional after local authoring works.

For v1, use small deterministic local fixtures and Python/SQLite or local PySpark functions. Full production Glue jobs, dbt lineage reconstruction, warehouse backfills, model calls and MCP are outside this experiment.

## Credit and time gates

Spend on **one narrow proof**, then decide. Reuse the current repository, local dependencies and fictional/public inputs. Avoid cloud compute, remote model calls and parallel product builds during this stage.

| Gate | Evidence required | Decision if it fails |
| --- | --- | --- |
| Technical comparator | Two independently authored transformations; equality handles duplicate rows, nulls and schema differences in explicit tests | Fix comparison semantics before adding Spark |
| Useful counterexample | At least three different deterministic change classes, including a two-input join, reduce and replay; record checks and elapsed time | Reassess whether row shrinking adds value over a diff report |
| Authoring effort | At least three independent engineers attempt permitted problems without us writing their oracle; compare setup time with their normal method | Simplify the contract or stop product expansion |
| Repeat use | At least two pilot teams elect to use it on a second, separate change or incident | Treat it as a one-off utility or contribute the reducer/handoff features upstream |

The generic local comparator and [three fictional differential classes](../benchmarks/DIFFERENTIAL_2026-11-11.md) now exist: null aggregate, two-input join fanout, and duplicate output. All reduce and replay in the local Python/SQLite setup; one null-aggregate case also reduces and replays under local PySpark, and the ANSI-default case covers a documented cross-version change. This satisfies a narrow technical proof, not the broader product gate: independent authoring, fair end-to-end comparison against existing workflows, acceptable cost on real workloads and repeat use remain outstanding. The earlier “five external engineers” and “six-week release” suggestions are planning hypotheses, not achieved milestones or reasons to publish before Kishan authorizes it.

## Next build order

1. Maintain the private CSV/JSONL reducer and browser docs; the JSONL and local comparator slices are implemented.
2. Test the comparator against independent tricky cases. The duplicate example demonstrates why output rows must be treated as a bag rather than a set; schema, null and crash behavior have explicit tests. Keep the marker contract narrow and avoid an AI agent.
3. The pinned local PySpark refactor and documented Spark 3.5.7→4.2.0 ANSI-default cases are complete. Long-lived workers reduced the two observations from 51.302→23.541 and 74.644→30.962 seconds while retaining fresh final replay. Keep this internal until a conservative adapter reset contract covers more than cache clearing and an A-B-A result check.
4. Compare end-to-end authoring and handoff time against Spark's built-in testing tools, DataComPy and a simple Hypothesis test where applicable.
5. The [private pilot protocol](PILOT_GUIDE.md) and empty de-identified result log are prepared. No participant has run it. External outreach, repository sharing, GitHub push or publication remains subject to Kishan's instruction.

**Current recommendation:** The technical investment has reached a pilotable private v1. Freeze broad feature work and test only the portable multi-input reviewed-handoff hypothesis. The refreshed competitor set makes a standalone reducer or general data-PR platform unattractive without independent pull. It is not worth paid infrastructure, a broad Spark platform, an AI agent or an adoption claim. BackfillGuard and Spark Regression CI remain documented alternatives rather than active builds.
