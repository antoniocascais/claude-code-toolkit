#!/bin/bash
# Adapter: run a Claude Code PreToolUse guard script UNCHANGED under Mistral Vibe.
#
# Usage: vibe-claude-guard.sh /path/to/original-claude-hook.sh
#
# Reads a Vibe pre_tool payload on stdin, translates it to the Claude Code
# PreToolUse shape the original script expects, runs the original unchanged,
# and translates its verdict back to Vibe's hook protocol:
#
#   original exit 0   -> allow    (exit 0, no stdout)
#   original exit 2   -> deny     (exit 0, {"decision":"deny","reason":...})
#   original other    -> failure  (non-zero exit; hooks.toml sets strict=true,
#                                   so Vibe denies the call — fail closed)
#
# The guard logic lives only in the original script. This adapter never
# reimplements any check, so the Vibe guard cannot drift from or weaken the
# original. If the original script is edited, the Vibe guard changes with it.
#
# Payload notes (verified against vibe/app_server/_hook_runner.py):
#   - tool_name arrives qualified (file_system.read_file, process.start, ...)
#   - tool_input already carries file_path for read_file/write_file/edit
#     (Vibe renames path -> file_path for hook payloads) and command for
#     bash/process.start, matching what the Claude scripts read.
#   - CLAUDE_PROJECT_DIR is a Claude Code env var the originals rely on;
#     Vibe does not set it. The hook process runs in the session cwd, which
#     is what CLAUDE_PROJECT_DIR meant under Claude Code, so we export it.

set -euo pipefail

original="$1"
input=$(cat)

tool_name=$(printf '%s' "$input" | jq -r '.tool_name // empty')
cwd=$(printf '%s' "$input" | jq -r '.cwd // empty')
cwd="${cwd:-$(pwd)}"

# Map Vibe's qualified (or leaf) tool name to the Claude Code name the
# original scripts case on. Accept both spellings for robustness.
case "$tool_name" in
  file_system.read_file|read_file)   claude_name="Read"  ;;
  file_system.write_file|write_file) claude_name="Write" ;;
  file_system.edit|edit)             claude_name="Edit"  ;;
  file_system.bash|bash)             claude_name="Bash"  ;;
  process.start|process_start)       claude_name="Bash"  ;;
  *) exit 0 ;; # not a tool shape these guards cover; allow
esac

# Build the Claude-shaped payload. tool_input passes through unchanged (see
# header note): the originals read .tool_input.file_path / .command, which
# Vibe's payload already provides.
claude_input=$(printf '%s' "$input" | jq -c --arg n "$claude_name" \
  '{tool_name: $n, tool_input: .tool_input, session_id: .session_id}')

set +e
output=$(printf '%s' "$claude_input" | CLAUDE_PROJECT_DIR="$cwd" bash "$original" 2>&1)
status=$?
set -e

case "$status" in
  0)
    # Allowed. Stdout must stay EMPTY: Vibe treats any non-JSON stdout as a
    # hook failure.
    exit 0
    ;;
  2)
    # The original blocked the call. Deliver its message as Vibe's deny reason.
    reason=$(printf '%s' "$output" | jq -Rs 'rtrimstr("\n")')
    printf '{"decision":"deny","reason":%s}\n' "$reason"
    exit 0
    ;;
  *)
    # The original errored. Fail closed: non-zero exit, and hooks.toml runs
    # these hooks with strict=true so Vibe denies the tool call.
    printf '%s\n' "$output" >&2
    exit "$status"
    ;;
esac
