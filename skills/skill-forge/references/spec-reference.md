# Shared skill format and runtime differences

## Portable entry point

Follow the [Agent Skills specification](https://agentskills.io/specification).
Put YAML between opening and closing `---` delimiters at the start of `SKILL.md`.

| Field | Guidance |
|---|---|
| `name` | Required. Match the directory name. Use 1–64 lowercase letters, digits and single internal hyphens. |
| `description` | Required. Use 1–1024 characters. Explain the task and when to select it. Quote YAML-sensitive text. |
| `compatibility` | Optional. State required clients, system packages or network access in at most 500 characters. |
| `license` | Optional. Identify the license or point to its bundled text. |
| `metadata` | Optional string-to-string map for author, source and other annotations. |
| `allowed-tools` | Experimental. The specification uses a space-separated string. Check how each client parses tool patterns containing spaces. |

## Discovery and selection

| Client | Typical roots | Explicit selection | Manual-only setting |
|---|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | Project `.agents/skills`, user `~/.agents/skills` | `$skill-name` | `agents/openai.yaml` policy below |
| [Vibe](https://docs.mistral.ai/vibe/code/cli/skills) | Configured `skill_paths`, trusted project and user `.vibe/skills` or `.agents/skills` | `/skill-name` in the CLI | `disable-model-invocation: true` |
| [Claude Code](https://code.claude.com/docs/en/skills) | Project `.claude/skills`, user `~/.claude/skills` | `/skill-name` | `disable-model-invocation: true` |

Codex CLI can omit descriptions from the initial catalog. Check the actual
client's skill list and source path when diagnosing missing or duplicate skills.
A picker entry alone does not demonstrate automatic selection.

For explicit-only use, keep the frontmatter flag for Claude Code and Vibe.
Merge this policy into the skill's `agents/openai.yaml`, preserving existing UI
and dependencies. Use YAML booleans.

```yaml
policy:
  allow_implicit_invocation: false
```

On Claude Code and Vibe, `user-invocable: false` hides the slash command while
leaving model invocation available. Combining it with manual-only mode can
remove both invocation paths.

## Permissions and execution

- Claude Code can pre-approve tools via `allowed-tools`. Vibe reads the field
  without enforcing it. Use each client's permission controls for restrictions.
  For complex Claude tool patterns, a supported YAML list preserves spaces.
  Avoid comma-delimited strings that leave punctuation in parsed tool names.
- Claude-specific substitutions such as `$ARGUMENTS` and `${CLAUDE_SKILL_DIR}`,
  isolated execution, model overrides and hooks need explicit client support.
  Keep required behavior understandable when another client reads plain Markdown.
- A provider-specific skill can declare its dependency in `compatibility`.
  Verify the prerequisite before acting. Descriptive metadata alone cannot
  enforce that a runtime, tool or data directory exists.
