# Skill Spec Quick Reference

Condensed field reference for quick lookup. For full context and examples, see the main SKILL.md.

## Required Frontmatter

- `name`: lowercase, hyphens, ≤64 chars, must match directory name
- `description`: what + when (triggers), third person, ≤1024 chars

## Optional Frontmatter (base spec — portable)

- `allowed-tools`: pre-approved tools (space-delimited or YAML list) [experimental]
- `license`: SPDX id (e.g., `MIT`), with the full text in `LICENSE.txt`
- `compatibility`: environment requirements, ≤500 chars
- `metadata`: string-to-string map; `author` and `source` go here, not at the top level

## Optional Frontmatter (Claude Code extensions)

- `disable-model-invocation`: `true` to prevent Claude auto-invocation (default: `false`)
- `user-invocable`: `false` to hide from slash command menu (default: `true`)
- `argument-hint`: autocomplete hint for expected arguments
- `model`: model override: `haiku`, `sonnet`, `opus`, `fable`, `inherit`, or a full model ID (e.g. `claude-sonnet-5`)
- `effort`: `low` | `medium` | `high` | `xhigh` | `max` — overrides session effort for the whole invocation (also valid in agents/*.md and commands/*.md)
- `context`: `fork` for isolated sub-agent execution
- `agent`: agent type when forked (e.g., `Explore`, `Plan`, `general-purpose`)
- `hooks`: skill-specific lifecycle hooks (see `hooks.md`)

## Body Guidelines

- Keep under 500 lines
- Use progressive disclosure: split to references/ when approaching limit
- No time-sensitive information
- Consistent terminology
- Use imperative/infinitive form for instructions

## Resource Types

| Type | Purpose | Context Loading |
|------|---------|-----------------|
| `scripts/` | Executables for deterministic tasks | Run as black-box, don't read into context |
| `references/` | Documentation, API specs | Loaded on-demand when needed |
| `assets/` | Templates, images, fonts, static files | Used in output, not loaded into context |

## Directory Structure

```
skill-name/
├── SKILL.md           # Required entry point
├── LICENSE.txt        # Full license text, if the skill is shared
├── scripts/           # Executables (run, don't read)
├── references/        # Docs loaded as needed
│   └── examples/      # Example outputs (allowed subdirectory)
└── assets/            # Templates, images, fonts, static files
```

## Reference Files

- Keep one level deep from SKILL.md (except `examples/` subdirectories)
- Files >100 lines should include a TOC at the top

## Description Budget

Skill descriptions are loaded into context at startup. Budget is 2% of context window (fallback: 16K chars). If many skills exist, some may be excluded — check with `/context`.
