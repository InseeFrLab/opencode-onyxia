---
description: Scan the working tree and staged changes for leaked secrets before committing
agent: build
---

Scan this repository for secrets before a commit. Read-only: report, do not
fix anything without asking.

Load the `onyxia-security-audit` skill and run its audit on the working tree
and staged changes: credential patterns, hardcoded S3/MinIO endpoints and
buckets, tokens embedded in git remote URLs, recent history, reproducibility
gaps. Report the table it defines (file/location → pattern → severity), never
print a matched secret in full, and point to `git-workflow-ds` (revoke/rotate
first, then purge history) and `vault-secrets-onyxia` for a real leak.
