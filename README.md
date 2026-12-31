# claude-code-toolkit

My Claude Code configs — grab what you need.

## What's Inside

[Shared instructions for Codex and Vibe](AGENTS.md.example) · [Mistral Vibe setup](vibe/README.md) · [T3 Code settings](t3/README.md)

### Skills
| Skill | Description |
|-------|-------------|
| `skill-forge` | Creates and validates shared skills for Codex, Claude Code and Mistral Vibe |
| `pr-review` | Code review for diffs, commits, branches, PRs — correctness/security scanners plus an SRE operational-risk lens, with scope-aware secret scans and explicit coverage gaps |
| `note-taking` | Task notes + knowledge base management (includes daily log promotion) |
| `daily-log` | Per-project daily session log — mid-level summaries with notes.md promotion flags |
| `planner` | Task capture and organization |
| `workflow-review` | Reviews CC sessions via [BM25 cross-session search](https://eric-tramel.github.io/blog/2026-02-07-searchable-agent-memory/) and proposes workflow improvements (CLAUDE.md updates, new skills, underused features) |
| `ctask` | Local task tracker — manages tasks, dependencies, comments, labels via SQLite |
| `quiz` | Conversation quiz generator — tests understanding of what was discussed |
| `stop-slop` | Removes AI writing tells from prose — vendored from [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop) (MIT) |
| `clarice` | Mock interview coach — runs realistic sessions (behavioral, technical, system design, challenge walkthrough) with weighted scoring, critical-miss detection, and detailed gap reports |
| `ask-fable` | Dispatches a task to the `fable` subagent with a prompt shaped the way Claude Fable 5 wants to be prompted, then holds a back-and-forth with it across turns |
| `test-audit` | Decides whether a test should exist — authoring gate, junk patterns, and pruning of test-only seams; adapted from [openclaw](https://github.com/openclaw/openclaw/blob/main/.agents/skills/test-audit) (MIT) |
| `test-quality` | Unit test generation and review — boundary/error-path coverage, mutation testing, weak-assertion detection |
| `latex-presentation` | LaTeX Beamer decks — theme selection, font pairing, TikZ diagrams, overlays (user-invoked only) |
| `visual-explainer` | Renders a discussion, architecture, or wall of text as a self-contained HTML page |
| `visual-pr-brief` | One-page Before/After diagram of a PR (SVG + PNG) with impact, risks and affected scope. Claude writes a JSON spec; a Docker container draws it, so every brief shares one visual language |
| `web-sandbox` | Runs web search and page fetches inside a Docker container instead of on the host, with every query logged |
| `security-audit` | Source-first security review and full codebase audits with structured findings — vendored from [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) (MIT) |
| `memory-review` | Reviews this project's auto-memory in a local browser page (remove checkbox and comment per memory), then applies the report to the memory files (user-invoked only) |
| `kernel-cve-check` | Kernel CVE exposure from the kernel.org CNA records for hosts trivy/arch-audit can't scan (Arch, Manjaro) — current vs candidate version, filtered to loaded/installed modules |
| `user-context` | Explicit, read-only handover from a knowledge article or project notes and the three latest available sessions |

### Commands
| Command | Description |
|---------|-------------|
| `user/context` | Manual Claude command for the same read-only handover as `user-context` |

### Agents
| Agent | Description |
|-------|-------------|
| `fable` | Claude Fable 5 agent for the hardest, longest-horizon work — multi-hour implementations, deep debugging, whole-repo review |
| `executor` | Implements a fully-specified coding task from a written spec — executes, does not design |
| `infra-auditor` | Audits CI, Terraform, Kubernetes, and Helm changes for operational risk — unpinned load-bearing dependencies, green-but-wrong gates, blast radius. Read-only |
| `adversarial-reviewer` | Judges whether added code needs to exist, with an executable deletion probe per construct. Read-only |
| `ponytail` | Reviews a diff, repo, or `ponytail:` debt ledger for over-engineering and returns a ranked list of what to delete. Adapted from [ponytail](https://github.com/DietrichGebert/ponytail) (MIT) |

### Output Styles
- `output-styles/kitty-safe.md` — Drops blockquotes and italics, which render unreadably in Kitty

### Hooks & Utilities

`PreToolUse` guards (wire up in `settings.json`):
- `bin/claude-block-sensitive-files.sh` — Blocks Read/Edit/Write/Glob/Grep on secret-looking paths
- `bin/claude-block-sensitive-bash.sh` — Blocks bash commands touching secret files (suffix-anchored name patterns + gitignore sweep with a benign-name allowlist)
- `bin/claude-validate-git.sh` — Catches unsafe git operations (e.g. committing straight to `main`)
- `bin/claude-validate-build.sh` — Validates build/test invocations
- `bin/claude-block-absolute-paths.sh` — Forces relative paths so `Bash(git log:*)`-style permission rules stay grantable

Session continuity — keeps durable state from being summarized away by compaction:
- `bin/claude-precompact-checkpoint.sh` — `PreCompact`: snapshots cwd, branch, and git status to `$TMPDIR/claude-state-$session_id.md`. Runs for manual and auto compaction alike, since `SessionStart(compact)` fires on both
- `bin/claude-compact-reinject.sh` — `SessionStart(compact)`: writes that checkpoint back into context as ground truth over the lossy summary
- `bin/claude-mark-daily-log.sh` — `PostToolUse(Write|Edit|Bash)`: flags that this session wrote today's daily log, through the Write tool or a shell redirect
- `bin/claude-precompact-daily-log-guard.sh` — `PreCompact(manual)`: blocks `/compact` until this session has logged. The flag is per-session and consumed on use, so a sibling session logging the same project won't satisfy it

See [Surviving Compaction](#surviving-compaction) for how the four fit together. Requires `jq`.

Statusline & telemetry:
- `bin/claude_code_statusline.sh` — Statusline integration. Shows context use against the auto-compact window, plus session, weekly, and per-model limits when `/usage` reports them
- `bin/claude_code_capture_usage.py` — Token usage capture for the statusline
- `bin/claude_code_capture_context.py` — Context-window capture for the statusline

### Config Template
`AGENTS.md.example` — Personal instructions template with:
- Long-run behaviour: when to keep going, when to stop, how to report
- Git commit style guidelines
- Code comment philosophy
- Communication protocols

## Surviving Compaction

When a session runs long, Claude Code replaces the conversation with a summary. You keep the gist and lose the specifics: which branch you were on, what you had edited but not committed, which question you had already settled. Four hooks in `bin/` narrow that loss.

Before compaction runs, `claude-precompact-checkpoint.sh` writes a short Markdown file to your temp directory, named after the session:

```
# Compaction checkpoint
- when: 2026-07-26T14:57:44+02:00
- trigger: auto
- cwd: /home/you/projects/thing

## branch
feat/some-work

## git status --short
 M src/parser.ts
?? notes.md
```

After compaction finishes, `claude-compact-reinject.sh` reads that file and prints it. Claude Code feeds anything a `SessionStart` hook prints into the fresh context, so those facts reach Claude again with a note to trust them over the summary. The hook deletes the file as it reads it, so no checkpoint outlives the compaction it describes.

The other two hooks solve a different problem. Compact before you write your daily log and the summary becomes the only record of the work, which makes tomorrow's log guesswork. So `claude-mark-daily-log.sh` watches for a write to today's log file, and `claude-precompact-daily-log-guard.sh` turns down a manual `/compact` until it sees one:

```
No /daily-log recorded in this session since the last compaction.
Run /daily-log first, then /compact again.
```

That flag belongs to a single session, and the guard consumes it. Compact twice in one session and it asks you to log twice. A second window logging the same project will not let you through.

The guard covers the `/compact` you type and nothing else. Blocking automatic compaction costs more than a missing log entry: when Claude Code compacts to recover from a full context window, a hook that blocks it surfaces the API error underneath and kills your request.

`AGENTS.md.example` opens with a Compact Instructions block that asks the summarizer to keep files, decisions, and pending work. Claude Code reloads `CLAUDE.md` after compaction rather than passing it to the summarizer, so treat that block as a nudge. The checkpoint file does the real work.

## Setup

### 1. Clone

```bash
git clone https://github.com/antoniocascais/claude-code-toolkit.git
cd claude-code-toolkit
```

### 2. Run Setup

```bash
./bin/setup.sh --notes-folder /path/to/your/notes/folder
```

This processes `.example` templates, replacing paths with your config:

```bash
# Examples
./bin/setup.sh --notes-folder ~/Documents/claude
./bin/setup.sh --notes-folder ~/Documents/claude --config-path ~/my-claude-config
```

**Renders** these `.example` templates into `<CONFIG_PATH>`, substituting your notes path:
- `AGENTS.md`
- `commands/` — user/context
- `skills/` — daily-log, note-taking (incl. `scripts/scan-daily-logs.sh`), planner

Setup creates `CLAUDE.md` as a relative symlink to `AGENTS.md` when the
destination is free. On upgrades, merge any personal changes from the old
`CLAUDE.md` into `AGENTS.md` before replacing the old file with the link.
For global Codex and Vibe instructions, link `~/.codex/AGENTS.md` and
`~/.vibe/AGENTS.md` to the same rendered `<CONFIG_PATH>/AGENTS.md`.
Edit `AGENTS.md.example` for changes that should survive regeneration.

Everything else — the remaining skills, commands, and agents — is used straight from the repo checkout. Agents are also synced into `<CONFIG_PATH>/agents/`.

**Note:** The note-taking skill's `UserPromptSubmit` hook hardcodes `$HOME/.claude/` as the script path. If using a custom `--config-path`, update the hook command in `<CONFIG_PATH>/skills/note-taking/SKILL.md` manually.

### 3. Create Data Directories

```bash
mkdir -p /path/to/your/notes/folder/tasks_notes
mkdir -p /path/to/your/notes/folder/knowledge_base
```

### Notes recovery and upgrades

Refresh `daily-log` and `note-taking` together during setup. Update both
`user-context` and the Claude `user/context` command to keep their behavior
aligned. Review local customizations before overwriting generated files.

Recaps and ordinary appends work without Git. Before cleanup, promotion
marker changes or reopening a processed log, the skills require a clean
Git repository containing the notes and committed copies of existing targets.
Even unrelated untracked files can block these operations. Review outstanding
changes before committing anything. The skills never automatically commit
a dirty vault to make the check pass.

Promotions leave today's log open. An existing processed marker stops a new
append until you approve reopening and the recovery check passes. If a manual
compaction requires a fresh log entry, resolve any reopening blocker first.

### 4. Link to Claude Code (if needed)

If you used a custom `--config-path`:

```bash
ln -s /path/to/your/config/folder/CLAUDE.md ~/.claude/CLAUDE.md
ln -s /path/to/your/config/folder/agents ~/.claude/agents
ln -s /path/to/your/config/folder/commands ~/.claude/commands
ln -s /path/to/your/config/folder/skills ~/.claude/skills
ln -s /path/to/your/config/folder/output-styles ~/.claude/output-styles
ln -s /path/to/your/config/folder/bin/claude_code_statusline.sh ~/.claude/statusline.sh
ln -s /path/to/your/config/folder/bin/claude_code_capture_usage.py ~/.claude/claude_code_capture_usage.py
```

`setup.sh` offers to create these symlinks for you. It also offers to link `settings.json` — worth skipping if your config folder is a git repo you push, since every permission tweak then becomes a commit.

## Skill-Specific Setup

### ctask (Local Task Tracker)

Requires a `ctask` bash wrapper script on your `$PATH`. The wrapper is a thin CLI over a local SQLite database — it handles task CRUD, comments, dependencies, and labels.

**Setup:**
```bash
ln -s "$(pwd)/skills/ctask/bin/ctask" ~/bin/ctask   # or anywhere on $PATH
```

Override the database location with `CTASK_DB` env var (default: `~/Documents/claude/tasks.db`). Database auto-initializes on first use.

**Requirements:** `sqlite3`

### clarice (Mock Interview Prep)

Simulates realistic mock interviews tailored to your CV and target role. Supports behavioral, technical, system design, and challenge walkthrough formats. Generates a scored report with gap analysis and actionable prep advice.

**Invocation:** `/clarice`

**Usage:** Place files in the working directory before invoking:
- **CV/Resume** (required): filename starting with `cv` or `resume` (e.g., `cv.pdf`, `resume-2026.md`)
- **Job Description** (required): filename starting with `jd` or `job` (e.g., `jd.md`, `job-senior-sre.txt`)
- **Context** (optional): `*context*.md` — company notes, interview stage, focus areas, known gaps

Supported formats: `.md`, `.txt`, `.pdf`, `.docx`

**Output:** Two files per session — `clarice-{SESSION_ID}-context.md` (confirmed interview context) and `clarice-{SESSION_ID}-report.md` (scored assessment with strengths, concerns, and prep checklist). Tracks progress across sessions.

### web-sandbox (Isolated Web Access)

Runs searches and page fetches in a Docker container so untrusted pages never touch the host. Reuses your existing host login by read-only mounting `~/.claude/.credentials.json` — log in on the host first.

**Setup:**
```bash
cd skills/web-sandbox && make build   # one-time
```

Queries and fetched URLs are logged to `skills/web-sandbox/logs/`, which is gitignored — it is a record of your browsing and should not be committed.

**Requirements:** `docker`, a host Claude login

### workflow-review

No setup required. Uses BM25 search over `~/.claude/projects/` transcripts — runs on-demand via `/workflow-review`.

**Dependencies:** `uv` (for inline script deps)

## License

Copyright (C) Antonio Cascais. Licensed under [AGPL-3.0-only](LICENSE), except for the parts below.

Each skill folder has its own license file, so keep that file when you copy a single skill.

These come from other projects, are MIT licensed, and belong to their authors:

- `stop-slop`: [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop)
- `security-audit`: [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill)
- `test-audit`: [openclaw](https://github.com/openclaw/openclaw)
- `ponytail` (agent): [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail)
