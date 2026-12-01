# Authoring pilot guide

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

**Status:** Prepared locally on 11 November 2026. No pilot participant has run this protocol, no outreach has occurred, and no result row should be added on another person's behalf.

## Question this pilot answers

Can a data engineer who did not build BugSeed turn one permitted, deterministic before/after data-pipeline difference into a reduced replay package without hands-on help from the project author? The pilot measures authoring burden and handoff value. It is not a product demo, a contest, or a request to use employer/customer data.

## Participant and case rules

- Use a case the participant is allowed to copy and inspect. Prefer a small fictional, open-source, or newly authored fixture. Do not use production extracts, secrets, personal data, or proprietary transformation code.
- The case must have two deterministic local transformations that consume the same CSV or JSONL inputs. A schema, row-value, duplicate-count, null, or selected engine-error difference is in scope.
- Performance-only, intermittent, networked, destructive, and credentialed jobs are out of scope.
- The participant authors or adapts both wrappers and decides what difference matters. Kishan and the BugSeed author may explain the written instructions but must not write or repair the oracle during the timed attempt.
- Stop after 60 minutes. A blocked or abandoned attempt is a result, not a failure by the participant.

## Setup supplied to the participant

Give the participant a private copy of this repository only after Kishan authorizes that sharing. Point them to:

1. [The generic differential contract](../examples/differential/README.md), including its reusable `differential.py` runner.
2. The installed starter command: `bugseed-new-differential --out PATH_TO_NEW_FOLDER`, optionally with `--format jsonl`. The command must be run before timing starts only if every participant receives the generated folder; otherwise include it in setup time.
3. [The manifest format and trust boundary](PRODUCT_SPEC.md#5-technical-design-and-contracts).
4. The baseline command: `bugseed-check PATH_TO_CASE/case.json`. It executes trusted case code once but does not reduce or export.
5. The reduction command: `python bugseed.py PATH_TO_CASE/case.json --out PATH_TO_NEW_EXPORT`.
6. The export review rule: inspect every file, then run `python replay.py` from the exported folder.

Do not preselect a trigger row, edit the participant's scripts, reveal benchmark answers, or silently install dependencies during the attempt. Record setup problems exactly as encountered.

## Timed workflow

Use a monotonic timer or ordinary stopwatch. Record minutes to one decimal place; do not reconstruct times later.

| Phase | Start | Stop | Evidence |
| --- | --- | --- | --- |
| Understand contract | Participant begins reading | Can explain the expected JSON envelope and selected difference | Notes only |
| Author wrappers | Starts editing | Both scripts run independently and emit valid envelopes | Commands and exit codes |
| Establish oracle | Starts comparator setup | Full fixture produces the intended BugSeed marker | Marker category, no private output values |
| Reduce and review | Starts BugSeed | Export exists, formatted `review.html` inspected, replay run | Report counts, replay exit |
| Normal-method baseline | Starts participant's usual manual/custom-test approach on a second comparable case | Gets a shareable reproducer or stops | Tool used, minutes, outcome |

Use a second comparable case for the normal-method baseline to reduce direct carry-over. Alternate which method goes first across participants when practical. With only three people this is directional evidence, not a controlled study.

## Result fields

Append one row to `pilot/attempt-log.csv` only from observed evidence. Use a random participant label such as `P01`; do not store names, employers, repository URLs, fixture values, stack traces, or code. Boolean fields are `yes` or `no`; unavailable values are blank.

- `case_class`: for example null, duplicate, join, schema, engine-error, or other.
- `bugseed_minutes` and `normal_method_minutes`: end-to-end timed minutes, including setup.
- `useful_export`: participant and reviewer agree the reduced package is easier to hand off than the original.
- `fresh_replay`: the exported replay succeeds in a separate permitted environment.
- `hands_on_help`: whether anyone else edited the oracle or case; a `yes` attempt cannot satisfy independent authoring.
- `would_use_again`: asked only after the attempt; this is stated intent, not repeat-use evidence.
- `blocker_code`: one of `none`, `contract`, `wrapper`, `dependency`, `runtime`, `reduction`, `review`, `privacy`, or `other`.

Free-text notes must remain non-sensitive and describe workflow friction, not source data.

## Decision rule

Run at least three independent attempts before changing the product direction. The current proposed gate is:

- at least two participants create a useful replay package without hands-on oracle edits;
- median BugSeed authoring-and-handoff time is no worse than the participants' comparable normal-method attempts, or the package is judged materially more useful despite modest extra time; and
- at least one participant returns with a second separate case within four weeks before claiming repeat use.

If fewer than two participants finish, first classify the blocker. Simplify the contract only when the evidence points to a repeated fixable obstacle. If the oracle remains the dominant cost or nobody returns, stop broad feature expansion and consider contributing the reducer/export pieces to an existing tool.

These thresholds are decision aids, not success probabilities. Do not publish participant results, contact engineers, or share this private repository until Kishan explicitly authorizes it.
