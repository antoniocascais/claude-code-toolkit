#!/usr/bin/env bash
# PostToolUse(Write|Edit|Bash): flag that THIS session wrote today's daily log, so
# the PreCompact(manual) guard lets /compact through.
#
# Keyed on the file that landed, not on the skill being dispatched. A user-typed
# /daily-log expands inline as prompt text and never produces a Skill tool call,
# so matching on dispatch caught only the runs Claude initiated and silently
# missed every one the user started. Watching the write also means a run that
# dies before producing a log no longer unlocks compaction.
#
# Bash is watched too: under auto mode the log gets appended with a heredoc
# instead of the Write tool, and that carries no tool_input.file_path, so the
# guard blocked a session that had in fact logged twice. Requiring a redirect
# into a daily_log path AND a fresh mtime keeps a plain `cat`/`tail` of the log
# from unlocking compaction on its own.
#
# The command need not name today's file literally. An append that builds the
# path at runtime - daily_log/$(date +%F).md, or via a variable - never contains
# the literal date, so a substring match on it missed real logging runs and
# blocked compaction after the log had been written. The mtime check is what
# actually proves a write happened, so when the literal name is absent the target
# is found by globbing today's logs instead of parsed out of the command.
set -euo pipefail

umask 077

input=$(cat)
sid=$(printf '%s' "$input" | jq -r '.session_id // "unknown"')
path=$(printf '%s' "$input" | jq -r '.tool_input.file_path // empty')
flag="${TMPDIR:-/tmp}/daily-log-done.${sid}"

# Only today's log counts: /note-taking rewrites older logs when it promotes
# flagged items, and that must not pass for having logged this session.
today=$(date +%F)

case "$path" in
  */daily_log/"$today".md) touch "$flag"; exit 0 ;;
esac

cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty')
[ -n "$cmd" ] || exit 0

# Must touch a daily_log path and redirect into it, not merely read it.
case "$cmd" in
  *daily_log/*) ;;
  *) exit 0 ;;
esac
case "$cmd" in
  *">"*|*tee*) ;;
  *) exit 0 ;;
esac

# Preferred: the command names today's log literally.
target=$(printf '%s' "$cmd" | grep -oE "[^ '\"]*daily_log/$today\.md" | head -1 || true)

# A literal name is not necessarily a usable path: an unexpanded $HOME or other
# variable survives the grep and names no file. Discard it and let the glob run,
# rather than treating an unresolvable match as failure.
if [ -n "$target" ] && [ ! -f "$target" ]; then
  target=""
fi

# Fallback: the path was computed at runtime, or the literal one did not resolve.
# Find today's log by globbing; the mtime check below still decides.
if [ -z "$target" ]; then
  for candidate in "$HOME"/Documents/claude/tasks_notes/*/daily_log/"$today".md; do
    [ -f "$candidate" ] || continue
    if [ -n "$(find "$candidate" -mmin -2 2>/dev/null || true)" ]; then
      target="$candidate"
      break
    fi
  done
fi

[ -n "$target" ] || exit 0
[ -f "$target" ] || exit 0

# A fresh mtime confirms this call actually wrote the file.
if [ -n "$(find "$target" -mmin -2 2>/dev/null || true)" ]; then
  touch "$flag"
fi

exit 0
