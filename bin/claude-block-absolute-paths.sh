#!/bin/bash
# Claude Code hook: Block absolute paths in Bash commands when a relative path would work
# If a path resolves within CWD or CLAUDE_PROJECT_DIR, force relative path usage
set -euo pipefail

input=$(cat)
tool_name=$(echo "$input" | jq -r '.tool_name')
command=$(echo "$input" | jq -r '.tool_input.command // empty')

[[ -z "$command" ]] && exit 0

cwd=$(pwd)
project_dir="${CLAUDE_PROJECT_DIR:-$cwd}"

# Drop QUOTED heredoc bodies before scanning. A file whose content mentions a
# local path is not a command using an absolute path, so scanning the body
# produces false rejections - including on this hook's own source.
#
# Only quoted delimiters (<<'EOF', <<"EOF") are skipped. An unquoted <<EOF body
# still undergoes command substitution when bash runs it, so a path inside
# $(...) there is genuinely executed and must stay checked. Unrecognised forms
# fall through to being scanned: this fails closed, at the cost of occasionally
# flagging a path that was only ever text.
scan=$(printf '%s\n' "$command" | awk -v q="'" '
  BEGIN { n = 0 }
  {
    # Inside a heredoc body: consume until the pending terminator.
    if (n > 0) {
      line = $0
      if (dash[1]) sub(/^[ \t]+/, "", line)   # <<- strips indentation, << does not
      if (line == mark[1]) {
        for (i = 1; i < n; i++) { mark[i] = mark[i+1]; dash[i] = dash[i+1] }
        n--
      }
      next
    }

    print   # the command line itself is real command text

    # Queue every quoted heredoc opened on this line, in bash order.
    re = "<<-?[ \t]*(" q "[A-Za-z_][A-Za-z0-9_]*" q "|\"[A-Za-z_][A-Za-z0-9_]*\")"
    rest = $0
    while (match(rest, re)) {
      tok = substr(rest, RSTART, RLENGTH)
      pre = substr(rest, 1, RSTART - 1)
      # A preceding "<" means this is a <<< herestring, not a heredoc.
      if (length(pre) == 0 || substr(pre, length(pre), 1) != "<") {
        d = (tok ~ /^<<-/) ? 1 : 0
        m = tok
        sub(/^<<-?[ \t]*/, "", m)
        gsub("[" q "\"]", "", m)
        n++; mark[n] = m; dash[n] = d
      }
      rest = substr(rest, RSTART + RLENGTH)
    }
  }')

# Extract all absolute paths from the command
# Matches paths starting with / or ~ that look like file paths
while IFS= read -r abs_path; do
  [[ -z "$abs_path" ]] && continue

  # Expand ~ to $HOME
  expanded="${abs_path/#\~/$HOME}"

  # Skip standard system paths — these are never "local".
  # /tmp is here because scratchpad and temp files are legitimately absolute.
  case "$expanded" in
    /usr/*|/bin/*|/sbin/*|/etc/*|/dev/*|/proc/*|/sys/*|/var/*|/opt/*|/lib/*|/run/*|/tmp/*) continue ;;
  esac

  # Resolve to canonical path
  resolved=$(realpath -m "$expanded" 2>/dev/null || echo "$expanded")
  resolved_cwd=$(realpath -m "$cwd" 2>/dev/null || echo "$cwd")
  resolved_project=$(realpath -m "$project_dir" 2>/dev/null || echo "$project_dir")

  # Check if path is within CWD or project dir
  rel_path=""
  if [[ "$resolved" == "$resolved_cwd"/* ]]; then
    rel_path="${resolved#$resolved_cwd/}"
  elif [[ "$resolved" == "$resolved_project"/* ]]; then
    rel_path="${resolved#$resolved_project/}"
  elif [[ "$resolved" == "$resolved_cwd" || "$resolved" == "$resolved_project" ]]; then
    rel_path="."
  fi

  if [[ -n "$rel_path" ]]; then
    # Normalize: avoid "./." for CWD-exact match
    suggestion="./$rel_path"
    [[ "$rel_path" == "." ]] && suggestion="./"
    echo "Style rule, not a permission denial: use the relative path '$suggestion' instead of '$abs_path'. Nothing is forbidden here — re-run the same command with the relative path and it will succeed. Do not report this as blocked." >&2
    exit 2
  fi
done < <(echo "$scan" | grep -oE '(~|/)[/a-zA-Z0-9._-]+' | sort -u)

exit 0
