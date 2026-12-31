---
name: pr-review
description: Reviews diffs, commits and PRs for correctness, security, deployment and rollback risk. Use for code review and merge readiness. For public disclosure and commit hygiene, use public-repo.
allowed-tools: Read Glob Grep Bash(git diff:*) Bash(git status:*) Bash(git log:*) Bash(git show:*) Bash(git branch:*) Bash(git merge-base:*) Bash(gitleaks:*) Bash(trufflehog:*) Bash(trivy:*) Bash(shellcheck:*) Bash(npm audit:*) Bash(yarn audit:*) Bash(pip-audit:*) Bash(safety:*) Bash(tfsec:*) Bash(checkov:*) Bash(hadolint:*) AskUserQuestion
license: AGPL-3.0-only
metadata:
  author: Antonio Cascais
  source: https://github.com/antoniocascais/claude-code-toolkit
---

# PR Review Skill

Reviews code changes with focus on quality, security, and consistency.

## Default Assumption: Public Repository

Unless explicitly stated otherwise, assume the repository is **publicly available**. This means:
- Any secret, credential, or API key pushed is considered compromised
- Internal URLs, IPs, hostnames should not be exposed
- Comments with sensitive internal context should be flagged
- Error messages should not leak internal architecture
- Be extra cautious with .env files, config files, CI/CD configs

## Phase 1: Determine scope

Use the requested scope and focus. Otherwise inspect the PR, branch and working
tree to infer them. Ask only when plausible alternatives would change the review.
Keep the review read-only unless edits were requested.

| Scope | Patch |
|-------|-------|
| Staged | `git diff --cached` |
| Unstaged tracked edits | `git diff` |
| All uncommitted | Inspect both patches and check `git diff HEAD` for their combined effect. List untracked files with `git ls-files --others --exclude-standard` and review them separately. |
| PR or feature branch | `git diff "$base...$head"` |
| Explicit endpoint comparison | `git diff "$from" "$to"` |
| Single commit | `git show "$commit"` |

For branch reviews, use the requested base, then the PR target, then the
target remote's default branch. For example, resolve its local tracking ref
with `git symbolic-ref --short "refs/remotes/$remote/HEAD"`. Verify the refs
and merge base. If unavailable, use forge metadata and the PR patch or ask
for the missing base. Check that the selected head matches the requested revision.

Use the same revisions, index flags and path filters for stats, file lists
and patches. Inspect merge resolutions relative to the relevant parents.

## Phase 2: Understand the problem

Infer intent from the request, PR description and relevant commits
(`git log --oneline "$base..$head"` for branch reviews). State material
assumptions. Ask only if missing intent prevents a correctness judgment.

## Phase 3: Auto-Detect Stack

Check for presence of:
- `package.json` / `yarn.lock` → Node.js
- `requirements.txt` / `pyproject.toml` → Python
- `go.mod` → Go
- `Cargo.toml` → Rust
- `Dockerfile` → Docker
- `*.tf` → Terraform
- `*.yaml` in k8s patterns → Kubernetes
- `.github/workflows/` → GitHub Actions

Note detected stack for context-aware analysis.

## Phase 4: Triage (large diffs only)

For large changes, group the scoped diff by service or module. Follow any
requested focus. Otherwise start with migrations, deployment paths, security
boundaries and failure recovery. Continue through the remaining scope and
identify any areas left unreviewed. Ask for priorities only if a real limit
prevents covering the requested scope.

## Phase 5: Run scanners

Check local tool availability and supported flags first. Report each relevant
scanner's scope and outcome, including skipped checks and reasons, tool errors
and partial coverage. Continue manual review when a scanner is unavailable.
Redact sensitive values even in errors. Avoid sending code or credentials to
external verification services without authorization.

Choose a Gitleaks command matching the review. Run from the repository root.
Use verified commit IDs for history ranges.

| Scope | Command |
|-------|---------|
| Staged | `gitleaks git --pre-commit --staged --redact` |
| Unstaged tracked edits | `gitleaks git --pre-commit --redact` |
| Branch or outgoing commits | `gitleaks git --redact --log-opts="$base..$head"` |
| Single commit | `gitleaks git --redact --log-opts="${commit}^!"` |
| Individual untracked file | `gitleaks stdin --redact < "$file"` |

For all uncommitted work, combine the staged, unstaged and untracked checks.
Scan outgoing history even when an addition disappears from the final diff.
For a path-limited or endpoint-only review, pipe the exact selected patch to
`gitleaks stdin --redact` with pipeline failure detection. This checks patch
text including removed lines and context. Verify findings against the added
lines and disclose missing history or path-based detection. Inspect merge-only
changes separately if the history scan omits them.

Run other applicable scanners against the reviewed revision. If a tool needs
the entire project or an installed environment, label its broader coverage
and verify each finding against the diff. Skip it with a reason if the local
checkout does not represent the target. Use TruffleHog only with a matching
scope and authorized verification mode.

**Stack-specific:**
| Stack | Tool | Command |
|-------|------|---------|
| Node.js | npm audit | `npm audit --json` |
| Node.js | yarn audit | `yarn audit --json` |
| Python | pip-audit | `pip-audit` |
| Python | safety | `safety check` |
| Docker | trivy | `trivy fs .` |
| Docker | hadolint | `hadolint Dockerfile` |
| Terraform | tfsec | `tfsec .` |
| Terraform | checkov | `checkov -d .` |
| Terraform | trivy | `trivy config .` |
| K8s | trivy | `trivy config .` |
| Shell scripts | shellcheck | `shellcheck <file>` |

## Phase 6: Code Review

Analyze the diff for all categories. Be pragmatic—flag likely issues, skip obvious false positives.

When the diff touches infrastructure, deploy config, or anything that runs in production, **lead the report with 6.8** — operational risk outranks style.

### 6.1 Code Quality
- Best practices for detected stack
- Readability and maintainability
- Error handling appropriateness
- Test coverage (if tests exist)
- Idiomatic patterns
- Type safety issues

### 6.2 Codebase Consistency
- Match existing patterns in the repo
- Naming conventions alignment
- File organization consistency
- Don't introduce a 10th way of doing something

### 6.3 Security

**Manual checks:**
- Hardcoded secrets, API keys, passwords, connection strings
- SQL injection, XSS, command injection vectors
- Path traversal risks
- Auth/authz bypasses
- Insecure defaults (http vs https, weak crypto)
- Sensitive data in logs/errors/URLs
- Container: running as root, privileged mode, unverified base images

### 6.4 Bug Detection
- Logic errors, off-by-one
- Null/undefined handling
- Race conditions
- Resource leaks (unclosed handles, connections)
- Breaking changes to existing APIs

### 6.5 Dependencies
- Known vulnerable package versions
- Outdated dependencies with security patches
- Unpinned versions
- Suspicious or typosquatted package names

### 6.6 Performance
- N+1 query patterns
- Sync operations in async contexts
- Unbounded loops/recursion
- Memory leaks
- Missing pagination
- Blocking I/O in hot paths

### 6.7 Deprecations & Drift
- Deprecated APIs, functions, patterns
- Breaking changes in dependencies
- Hardcoded values that should be variables
- Environment-specific configs in shared code
- Configuration diverging from IaC patterns

### 6.8 Operational Risk (SRE lens)

Ask what this change does to a running production system, not just whether the code is correct.

- **Blast radius & rollback**: what breaks in prod if this is wrong, how hard is it to revert, is it backward-compatible with the currently-deployed version?
- **Deploy & runtime risk**: config changes, resource limits, startup/liveness/readiness probes, secrets handling.
- **Failure modes**: retries, timeouts, error handling, partial-failure behavior, idempotency.
- **Observability**: are the new code paths logged, metered, traced? Can this be debugged at 3am by someone who did not write it?
- **Migrations & data**: ordering, reversibility, downtime, dual-write/dual-read windows.
- **Scaling & cost**: hot paths, unbounded loops or memory, new external calls, added per-request latency.

When reviewing an unfamiliar codebase, explain the domain context behind a finding rather than assuming it — and say explicitly when something needs the original author or a domain expert rather than guessing.

## Phase 7: Report

Output a succinct markdown report:

```markdown
## PR Review: [brief title]

**Problem:** [1-2 sentences on what this PR solves]

**Scope:** [staged/branch/commits reviewed]

**Stack:** [detected tech stack]

### Scanner Results
| Tool | Scope | Result or reason skipped |
|------|-------|--------------------------|
| gitleaks | [revision range or patch] | [findings / clean / skipped / error] |

### Findings

#### CRITICAL
- `file:line` - [issue with brief context]

#### HIGH
- `file:line` - [issue]

#### MEDIUM
- `file:line` - [issue]

#### LOW
- `file:line` - [issue]

### Summary
- Critical: X | High: X | Medium: X | Low: X

### Review Score: X/20
[One sentence justification]

### Action Required
| Priority | Item |
|----------|------|
| blocker | ... |
| should fix | ... |
| consider | ... |
```

## Rating Scale

| Score | Meaning | Action |
|-------|---------|--------|
| 0-10 | Blocker issues | Reject, needs significant rework |
| 11-15 | Acceptable | Merge after addressing fixes |
| 16-17 | Good | Ready to merge, suggestions optional |
| 18-20 | Excellent | Merge immediately |

## Style Guidelines

Keep findings concise but contextual:
- Bad: "should use https here"
- Good: "http exposes data in transit, use https"

- Bad: "fix this null check"
- Good: "`user.email` accessed without null check - crashes if user not found"

Don't write a 50-page report. Focus on what matters.
