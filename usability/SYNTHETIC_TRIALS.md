# Synthetic usability trials

> **Note:** This was written while the repository was private. Where it calls the project or repository private, or says not to publish or share it, that is out of date. Everything else describes the project as it was then.

**Status:** Assistant-authored workflow evidence from 12 November 2026. These
are not independent people, external users, adoption, or proof that someone
would return. The real human-pilot log remains empty.

## Why run these

The first private v1 was technically usable but made a new user understand five
generated files before seeing a successful result. Validation and reduction
also printed raw JSON. These trials test whether the revised product path is
readable and repeatable without weakening the oracle or export review.

## Three isolated first-use paths

Each synthetic path starts in a separate temporary directory and uses a
different fictional case. Nothing is copied between them:

| Trial | First use | Selected difference | Format |
| --- | --- | --- | --- |
| S01 | Missing-value handling | missing discount preserved versus filled | CSV |
| S02 | Duplicate handling | duplicate retained versus deduplicated | CSV |
| S03 | Filter behavior | inactive record retained versus removed | JSONL |

Each path creates a ready example, checks the full baseline, reduces it,
creates formatted `review.html` plus Markdown/JSON alternatives, and runs the standalone replay. The command path is:

```text
bugseed-new-differential --example null --out MY_CASE
bugseed-check MY_CASE/case.json
bugseed MY_CASE/case.json --out MY_EXPORT
python MY_EXPORT/replay.py
```

Use `duplicates` or `filter` instead of `null`; the `filter` example infers
JSONL automatically. Human-readable output is now the default. Add `--json` to
`bugseed-check` or `bugseed` only for automation.

## Synthetic repeat use

Each isolated path then runs a second, different fictional case. This checks
that a return path works mechanically and that no output directory or prior
case state is reused. It is not behavioral repeat use because no person chose
to return.

The exact machine results are in
[`synthetic-results-2026-11-12.json`](synthetic-results-2026-11-12.json). A
fresh run is produced with:

```text
python usability/run_synthetic_trials.py
```

## Usability changes driven by the walkthroughs

- Added three safe, ready examples so a first run begins with success rather
  than an intentionally invalid equal baseline.
- Reduced the learning path to check, reduce, replay; comparator details are
  now a troubleshooting path.
- Replaced raw JSON with readable status, row reduction, review, and replay
  guidance. `--json` preserves stable automation output.
- Generated `START_HERE.md` uses absolute case/export paths to remove working
  directory ambiguity.
- Kept the empty authoring template for real cases and kept all trust/privacy
  warnings at the point of execution and export.

## What remains unknown

Only three real, permitted participants can answer whether the authoring
contract is understandable without project-author help. Only an unprompted
later case can establish repeat use. Synthetic passes must never be copied into
`pilot/attempt-log.csv` or reported as a success ratio.
