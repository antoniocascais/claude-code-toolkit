# Vibe configuration for this toolkit

[Mistral Vibe](https://github.com/mistralai/mistral-vibe) configuration that
mirrors what this toolkit does for Claude Code: same skills, same guard
hooks, same subagents.

These are **templates** of a live setup, following the repo convention of
`.example` files for personal configuration. The live files sit in `~/.vibe/`
and hold machine-specific absolute paths — replace the `/path/to/...`
placeholders when installing.

## Files

| File | Purpose |
| --- | --- |
| `config.toml.example` | User config: skill search path, model, approval policy, commit signature off |
| `hooks.toml.example` | The five pre-tool guards, ported from the Claude Code `PreToolUse` hooks |
| `hooks/vibe-claude-guard.sh` | Adapter that runs the original `bin/claude-*.sh` guards unchanged under Vibe |
| `agents/*.toml` | The subagents from `agents/`, converted to Vibe's TOML format |

## Install

1. Copy `config.toml.example` to `~/.vibe/config.toml` and `hooks.toml.example`
   to `~/.vibe/hooks.toml`, replacing the `/path/to/...` placeholders.
2. Copy `hooks/vibe-claude-guard.sh` to `~/.vibe/hooks/` and `agents/` to
   `~/.vibe/agents/`.
3. Restart Vibe — hooks and agents load only at startup.

## Deliberately not included

- **Global instructions (`~/.vibe/AGENTS.md`)** — the live file symlinks the
  private `CLAUDE.md`; see `../CLAUDE.md.example` for the public template.
- **The compaction cluster** (`claude-precompact-checkpoint.sh`,
  `claude-precompact-daily-log-guard.sh`, `claude-compact-reinject.sh`,
  `claude-mark-daily-log.sh`) — Vibe has no pre-compact hook event, so these
  have no equivalent. `claude-mark-daily-log.sh`'s flag file is read only by
  the PreCompact guard.
- **Secrets** — API keys live in the OS keyring or `~/.vibe/.env`, never in
  config files.

## How the hooks stay faithful

Each hook runs the original `bin/claude-*.sh` script **unchanged** through
`hooks/vibe-claude-guard.sh`, which translates Vibe's `pre_tool` payload and
verdict protocol to Claude Code's `PreToolUse` shape and back. The guard
logic lives only in the original scripts, so editing them changes the Vibe
guards too — it cannot drift or weaken. Every hook runs with `strict = true`:
a script failure denies the tool call (fail closed).
