# Contributing to BugSeed

BugSeed is private while its usefulness and safety boundaries are being tested. Repository access does not authorize sharing its contents, publishing results, or uploading employer/customer data. Kishan controls any later public release.

## Before opening a change

- Use fictional, openly licensed, or newly authored fixtures. Never commit production extracts, personal data, credentials, internal URLs, customer identifiers, proprietary transformations, or reporter attachments without explicit permission.
- Reproduction scripts execute as trusted local code. Review them before running. Temporary fixture folders are not a security sandbox.
- State the origin of every benchmark case and distinguish an adapted fixture from an upstream reporter's original attachment.
- A matching marker demonstrates an observed symptom, not root cause, privacy safety, or product demand.

## Local setup

Use Python 3.11 or newer in an isolated environment:

```text
python -m venv .venv
.venv/Scripts/python -m pip install . -r docs_site/requirements.txt
```

On Linux or macOS, use `.venv/bin/python`. Run the required checks:

```text
python -m unittest discover -s tests -v
python -m compileall -q bugseed.py bugseed_check.py bugseed_scaffold.py review.py replay.py tests examples experiments docs_site
python docs_site/build.py
python docs_site/check.py
```

The private GitHub workflow repeats these checks on Windows and Ubuntu. Spark experiments require separate pinned environments and are not part of routine CI.

## Change expectations

- Preserve existing source fixtures and never overwrite an output folder.
- Only a precisely selected failure may qualify. A timeout, launch failure, malformed result or different error must not be accepted as the target behavior.
- Keep a fresh-process final verification even when candidate evaluation uses an optimized adapter.
- Add a regression test for behavior changes and update measured documentation without turning one observation into a general performance claim.
- Rebuild `docs_site/dist` when a rendered Markdown source or navigation changes.
- Keep the pilot attempt log empty unless a real observed attempt followed the protocol. Do not invent or backfill user evidence.

## Pull-request description

Describe the user problem, the narrow change, verification commands, fixture provenance, trust/privacy implications, and remaining limitations. Screenshots are optional; never include sensitive source data. Do not claim Kishan completed assistant-authored implementation or benchmark work.
