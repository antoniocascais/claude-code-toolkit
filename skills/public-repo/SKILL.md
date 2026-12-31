---
name: public-repo
description: Review commits for public disclosure, portability and engineering clarity before committing or pushing to a public repository or a destination of unknown visibility. Also use when preparing a public commit message or reviewing outgoing history.
---

# Public repository review

Review the change from the perspective of a maintainer who has no access to the author's environment, chat or private issue tracker. A review request alone grants no permission to commit, push or rewrite history.

## Establish what will become public

- Identify the actual push destination for each ref. Check explicit targets, branch push settings and push URLs. A fork and its upstream can have different visibility.
- Query the forge for that exact repository. For GitHub, use `gh repo view OWNER/REPO --json visibility --jq .visibility` on the correct host. Missing remotes, offline or failed lookups, and ambiguous targets count as unknown. Apply the public checks without assuming that a push is authorized.
- Before a commit, inspect `git diff --cached --stat`, `git diff --cached` and the proposed message. Account for pathspecs, `-a` or amendments that change what Git will include. Flag unrelated work and preserve the user's staging choices.
- Before a push, inspect each outgoing commit's patch, message and author/committer metadata against the destination's known history. Include new branches, merge changes and annotated tag messages when applicable. A clean final tree can hide a disclosure in an earlier commit. If the range is uncertain, report the gap before publishing.

## Check disclosure and portability

- Look for credentials, private keys, sensitive configuration, internal hosts, customer data, private issue links and unintended identity details. Check fixtures, logs, generated files, binaries and screenshots as well as source. Never echo sensitive values in a finding.
- Distinguish intentional public attribution and public project references from accidental disclosure. Preserve required notices, sign-offs and attribution. Flag unexpected email addresses without silently changing Git identity.
- Replace machine-specific assumptions with supported configuration or portable examples where in scope. Check that documented commands, defaults and prerequisites make sense in a fresh checkout. Verify relevant examples when feasible.
- Stop before committing or publishing unresolved sensitive material. Identify the affected path or commit and suggest the smallest safe fix. A later deletion leaves earlier commits intact. Obtain explicit authorization before rewriting history.

## Make the engineering decision legible

- Read the contribution guide and recent comparable commits. Follow local conventions for subjects, scopes, issue links and trailers.
- Check that each commit serves one reviewable purpose and can be reverted without losing unrelated work. Suggest a split when it improves review or rollback. Leave the index alone during review.
- Lead with the specific behavior or failure the change addresses. For a substantial change, explain the constraint behind the approach and any meaningful trade-off. Name affected users, compatibility implications, rollout steps or limits only when relevant.
- Support claims with a regression test, reproduction, observed result or measurement. Distinguish expected benefits from measured outcomes. Omit invented impact, private context and generic claims about scale or reliability.
- Keep simple fixes short. Put durable rationale in the commit body and routine test output in the review summary or PR. A future maintainer should understand why the change was needed and what would break if reverted.

### Example

A commit for a single-use checkpoint and its regression test might read

```text
Prevent stale branch state from resurfacing after compaction

If the next snapshot fails after a branch switch, replaying the
previous checkpoint tells the agent to resume on the wrong branch.
Consume each checkpoint after replay so recovery falls back to the
current summary when no fresh snapshot exists.

The regression test runs recovery twice with one snapshot and
checks that the second attempt emits nothing.
```

## Finish

For review-only requests, lead with blockers and give concrete fixes or a proposed message. For authorized changes, recheck the exact content after edits. Report material verification gaps and keep optional wording suggestions separate from publication blockers.
