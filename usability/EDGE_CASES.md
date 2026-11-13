# Edge-case and defect report

**Status:** Active adversarial testing, 12 November 2026. All cases are
assistant-authored and local. This is technical QA, not human usability or
market evidence.

## Defects found in this testing round

| ID | Defect | User impact | Fix and regression |
| --- | --- | --- | --- |
| D1 | A JSONL reduction ending at `{}` crashed review generation because the root `$` path did not exist in the source-path map | A valid reduction could fail after the expensive search and produce no usable handoff | Source lookups now tolerate newly introduced structural paths; ready JSONL filter example and edge runner cover the empty object |
| D2 | Export files were written directly into the final destination | Any late copy/review/write failure could strand a partial folder that looked like an export and blocked a retry | Exports now build in a sibling staging folder and are renamed only after review succeeds; failures remove staging and leave no final folder |
| D3 | Generated wrappers projected only input columns, so an added transform key could be silently ignored | A user could believe a schema/value regression was compared when the new field was never observed | Generated wrappers now reject non-dictionary results and key-set mismatches; schema changes require an explicit custom wrapper |
| D4 | Timing out a runner on Windows left its child transform alive with temporary files open | Cleanup raised `WinError 32`; repeated attempts could leave orphan Python processes | Candidate checks and standalone replay now launch a process group and terminate the full process tree on timeout; the 50 ms nested-transform edge case verifies cleanup |
| D5 | Generated commands did not quote absolute paths | A case created under a folder containing spaces ran through APIs but failed when its guide was copied into a shell | Every generated case, export and replay path is now quoted; the spaced-path workflow checks both the guide and replay |
| D6 | Human-readable check/reduce output still emitted unquoted follow-up commands | The guide was safe, but copying the command printed by an installed CLI could split a spaced path | `bugseed-check` and `bugseed` now quote their emitted commands; the spaced-path case executes both CLIs and checks their text |
| D7 | Ctrl+C could bypass process-tree or export-staging cleanup | An interrupted run could leave a child transform or hidden partial staging directory behind | Candidate/replay communication now terminates the process tree on any interruption, and export staging catches `BaseException`; a simulated `KeyboardInterrupt` verifies no partial export |
| D8 | Markdown tables expanded the document beyond the mobile viewport | The browser hub validated structurally, but long comparison tables forced horizontal page overflow and made the report appear tiny | The renderer now wraps every Markdown and review table in a bounded horizontal scroller; validation fails on any unwrapped table and mobile screenshots are checked |
| D9 | Verification rewrote committed evidence with elapsed seconds and a random temporary path | A no-change test run created noisy diffs, making the evidence hard to review and reproduce | Machine results now contain only deterministic outcomes/counts; repeating both runners produces byte-identical JSON |
| D10 | The spaced-path assertion compared a temporary path alias with the canonical path printed by the CLI | Windows CI falsely reported a quoting failure even though check, reduce and replay all exited successfully | The assertion now resolves its expected case and replay paths exactly as the product does; Windows and Linux CI exercise it |
| D11 | The primary review opened as raw Markdown on a normal Windows setup | A real owner saw headings, pipes and backticks instead of a readable review, obscuring the most important handoff step | Every export now includes a self-contained `review.html` with formatted responsive tables, checkboxes and relative links to exported files; Markdown and JSON remain available |
| D12 | Copying a multiline PowerShell block left the owner at the `>>` continuation prompt | Backtick placement and rendered line breaks caused parser errors before BugSeed started, making the documented happy path unusable | A Python launcher now performs check → reduce → replay and opens the review; three double-clickable `.cmd` files and a one-line command avoid PowerShell continuation syntax |

## Automated adversarial matrix

Run:

```text
python usability/run_edge_cases.py
```

The machine result is
[`edge-results-2026-11-12.json`](edge-results-2026-11-12.json). It covers:

- untouched equal starters remain `NOT READY`;
- case and export paths containing spaces;
- existing output folders are never overwritten;
- transform exceptions and timeouts cannot become the selected failure;
- unexpected transform keys are rejected rather than ignored;
- invalid JSONL and ragged CSV fail before execution with actionable context;
- JSONL reductions ending in an empty object remain reviewable;
- a two-check budget exports a verified case without claiming minimality;
- late export failures are atomic and leave no misleading folder; and
- interrupted export publication leaves neither a final nor staging folder;
- non-ASCII paths and fixture values reduce and replay; and
- a damaged exported fixture fails standalone replay.
- an exported replay terminates a nested transform tree on timeout.

## Known boundaries, not defects

- Schema-changing transforms need a custom wrapper. The ready starters are for
  row/value/filter/duplicate differences, not a universal pipeline adapter.
- A selected stderr marker can still match the wrong causal bug. Fresh final
  verification proves the observable contract only.
- Trusted case code runs on the host. Timeouts and temporary directories are
  not a security sandbox.
- Minimality flags are deliberately narrow; budget exhaustion prevents a
  minimality claim but does not invalidate an otherwise verified export.
- Review cues can miss sensitive material. Atomic export does not make an
  export safe to share.

## Next defect-search areas

The next high-risk matrix is Windows/Linux parity for line endings,
interruption during the reduction search itself, and larger multi-input cases
near the check budget. CI now covers canonical quoted paths, non-ASCII paths
and fixture values on both operating systems; new cases should be added only
with deterministic expected outcomes.
