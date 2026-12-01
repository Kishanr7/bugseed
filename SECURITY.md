# Security policy

BugSeed deliberately runs user-supplied reproduction scripts. It is a trusted local developer tool, not a sandbox. A case script can access the same files, network, environment variables and credentials as the process that launches it.

## Supported version

BugSeed is a prototype. Only the current `main` branch is maintained. There is no release and no stability guarantee.

## Reporting a vulnerability

Report it privately on GitHub: open the repository's **Security** tab and choose **Report a vulnerability** ([direct link](https://github.com/Kishanr7/bugseed/security/advisories/new)). Only the maintainer can see the report. Do not open a normal issue containing exploit code, secrets, private paths, source fixtures, customer data, tokens or credentials.

Include the affected commit, a minimal fictional reproduction, impact, platform and suggested mitigation. Remove real identifiers and verify that the report itself is safe to share. Receipt does not imply a response deadline or bounty.

## Current security boundaries

- Temporary folders protect source fixture files from ordinary reducer writes; they do not isolate code execution.
- Review inventories are navigation aids and may miss sensitive information. They do not certify anonymization.
- Equality-preserving replacements can retain relationships and identifying structure.
- Dependency files are copied for review but never installed automatically by BugSeed.
- Persistent candidate workers are internal experiments. Fresh final replay remains authoritative because session state can leak across candidates.
- No product service, analytics, model call or hosted upload receives case data in the current prototype.
