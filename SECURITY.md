# Security policy

BugSeed deliberately runs user-supplied reproduction scripts. It is a trusted local developer tool, not a sandbox. A case script can access the same files, network, environment variables and credentials as the process that launches it.

## Supported version

Only the current `main` branch is evaluated during the private prototype stage. No public release or stability guarantee exists.

## Reporting a vulnerability

Use GitHub's private vulnerability-reporting or Security Advisory flow for `Kishanr7/bugseed` when available. If repository access does not expose that flow, contact Kishan privately before sending technical details. Do not open a normal issue containing exploit code, secrets, private paths, source fixtures, customer data, tokens or credentials.

Include the affected commit, a minimal fictional reproduction, impact, platform and suggested mitigation. Remove real identifiers and verify that the report itself is safe to share. Receipt does not imply a response deadline or bounty.

## Current security boundaries

- Temporary folders protect source fixture files from ordinary reducer writes; they do not isolate code execution.
- Review inventories are navigation aids and may miss sensitive information. They do not certify anonymization.
- Equality-preserving replacements can retain relationships and identifying structure.
- Dependency files are copied for review but never installed automatically by BugSeed.
- Persistent candidate workers are internal experiments. Fresh final replay remains authoritative because session state can leak across candidates.
- No product service, analytics, model call or hosted upload receives case data in the current prototype.
