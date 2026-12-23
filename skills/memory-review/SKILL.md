---
name: memory-review
description: Reviews this project's Claude Code auto-memory in a local browser page with a remove checkbox and comment per memory, then applies the resulting report to the memory files. Use when the user says /memory-review, review memories, prune memories, or clean up memory.
disable-model-invocation: true
argument-hint: "[apply [report-path]]"
allowed-tools:
  - Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/review.py *)
  - Read(~/.claude/projects/*/memory/**)
  - Read(~/.claude/memory-reviews/**)
license: AGPL-3.0-only
metadata:
  author: Antonio Cascais
  source: https://github.com/antoniocascais/claude-code-toolkit
---

# Memory review

## Phase 1: review (no argument)

1. Take the memory dir from the system prompt line "You have a persistent file-based memory at `<dir>`". The harness already resolved it (worktrees share the main repo's dir, `autoMemoryDirectory` may override), so never derive the slug yourself.
2. Run `python3 ${CLAUDE_SKILL_DIR}/scripts/review.py serve --memory-dir <dir>` with `run_in_background: true`. It prints the page URL and report path, opens the browser, and exits after the user submits.
3. Tell the user the URL and end the turn. Claude is re-invoked when the background command exits.
4. On re-invocation, check the exit code. Exit 0 means the report path on the `REPORT: ` line exists (not the last line: the harness appends its own exit line); non-zero means timeout or error, so report it and stop.

## Phase 2: apply (after re-invocation, or `apply [report-path]`)

1. With `apply` and no path, use the newest file in `~/.claude/memory-reviews/<slug>/`, where `<slug>` is the basename of the memory dir's parent. Otherwise the newest report is not guaranteed to be the one the user means.
2. Read the report, and read every memory it marks `remove` or comments on. Comments make no sense without the memory text.
3. Treat each comment as the user's instruction for that memory: edit description or body, merge into another memory, rename, fix staleness, or delete. Apply the general comment across memories. Propose fixes for the drift listed in the report (unindexed files, dangling index lines).
4. Present one change table: memory, action (delete / edit / merge / fix index), one-line summary. One table lets the user judge the whole change at once.
5. Ask one `AskUserQuestion` gate: apply all / apply edits only / cancel. Deletions are irreversible.
6. Apply edits with Edit and remove each deleted memory's `MEMORY.md` line. Keep frontmatter valid (`name`, `description`, `metadata.type`).
7. Hand the user one `! rm <file> ...` line for the deletions, with paths relative to `~`, and wait for it. A hook blocks `rm` from Claude: the user removes files themselves.
8. Run `python3 ${CLAUDE_SKILL_DIR}/scripts/review.py check --memory-dir <dir>`. It must exit 0 (every index line resolves, every file is indexed, MEMORY.md within 200 lines and 25KB); MEMORY.md loads only that much.
9. Report what changed under the headings **Blocked on me**, **Changed**, **Found**, in that order.
