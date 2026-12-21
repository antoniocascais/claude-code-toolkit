#!/usr/bin/env bats
# Tests for the usage meters on statusline line 2 (Session / Week / per-model).
#
# The script is driven end-to-end: stdin JSON in, two rendered lines out. Each test
# writes a fresh $USAGE_LOG fixture, which keeps needs_refresh() satisfied so the
# script never spawns a real `claude` TUI to re-scrape usage.

STATUSLINE="$BATS_TEST_DIRNAME/../bin/claude_code_statusline.sh"

setup() {
  TEST_DIR=$(mktemp -d)
  export USAGE_LOG="$TEST_DIR/usage.log"
}

teardown() {
  rm -rf "$TEST_DIR"
}

# Renders the statusline against the current fixture and strips ANSI + the age
# suffix, leaving stable text to assert on.
render() {
  local json
  json=$(jq -nc '{
    cwd: "/tmp",
    cost: {total_duration_ms: 2000, total_lines_added: 0, total_lines_removed: 0, total_cost_usd: 0},
    exceeds_200k_tokens: false,
    workspace: {current_dir: "/tmp", project_dir: "/tmp"},
    model: {display_name: "Opus 5"},
    context_window: {used_percentage: 0, context_window_size: 1000000}
  }')
  run bash -c "printf '%s' '$json' | $STATUSLINE | sed 's/\x1b\[[0-9;]*m//g'"
}

# A /usage scrape carrying all three meters, mirroring the real TUI layout:
# a promo line between the all-models and per-model sections, and the
# "what's contributing" block after it.
fixture_three_meters() {
  cat > "$USAGE_LOG" <<'EOF'
Settings  Status   Config Usage Stats
Current session
█████████████                                     26%used
Resets 8:10pm (Europe/Berlin)

Current week (all models)
████████████                                      24%used
Resets Aug 4, 6pm (Europe/Berlin)
+50% weekly limits promo through Aug 19 · clau.de/cc-50-promo

Current week (Fable)
██████████████                                    28%used
Resets Aug 4, 6pm (Europe/Berlin)

What's contributing to your limits usage?
92%ofyourusagecamefromsubagent-heavysessions
EOF
}

@test "renders the per-model meter with its label from the log" {
  fixture_three_meters
  render
  [ "$status" -eq 0 ]
  [[ "$output" == *"Fable: 28%"* ]]
}

@test "per-model meter does not disturb session or week meters" {
  fixture_three_meters
  render
  [[ "$output" == *"Session: 26%"* ]]
  [[ "$output" == *"Week: 24%"* ]]
}

@test "week meter stops at the per-model section instead of absorbing its percentage" {
  fixture_three_meters
  render
  # 28% belongs to Fable; the week meter must not pick it up, and the promo
  # line's +50% must not leak in either.
  [[ "$output" != *"Week: 28%"* ]]
  [[ "$output" != *"Week: 50%"* ]]
}

@test "shared weekly reset is printed once, on the week meter only" {
  fixture_three_meters
  render
  [[ "$output" == *"Week: 24% (↻ 4th Aug. 6pm)"* ]]
  # Fable resets at the same time — no second copy of the timestamp.
  [[ "$output" != *"Fable: 28% (↻"* ]]
}

@test "per-model meter shows its own reset when it differs from the week's" {
  cat > "$USAGE_LOG" <<'EOF'
Current session
█████                                             10%used
Resets 8:10pm (Europe/Berlin)

Current week (all models)
████████████                                      24%used
Resets Aug 4, 6pm (Europe/Berlin)

Current week (Fable)
██████████████                                    28%used
Resets Aug 7, 9am (Europe/Berlin)
EOF
  render
  [[ "$output" == *"Fable: 28% (↻ 7th Aug. 9am)"* ]]
}

@test "meter label follows the log rather than being pinned to Fable" {
  cat > "$USAGE_LOG" <<'EOF'
Current session
█████                                             10%used
Resets 8:10pm (Europe/Berlin)

Current week (all models)
████████████                                      24%used
Resets Aug 4, 6pm (Europe/Berlin)

Current week (Opus)
██████████████                                    77%used
Resets Aug 4, 6pm (Europe/Berlin)
EOF
  render
  [[ "$output" == *"Opus: 77%"* ]]
  [[ "$output" != *"Fable"* ]]
}

@test "no per-model meter is rendered when the log has none" {
  cat > "$USAGE_LOG" <<'EOF'
Current session
█████████████                                     26%used
Resets 8:10pm (Europe/Berlin)

Current week (all models)
████████████                                      24%used
Resets Aug 4, 6pm (Europe/Berlin)
EOF
  render
  [[ "$output" == *"Week: 24%"* ]]
  # An absent meter must vanish, not report 0%.
  [[ "$output" != *"0%"*"─┘"* ]] || [[ "$output" == *"ctx: 0k"* ]]
  [[ "$output" != *"(all models):"* ]]
}

@test "an all-models-only log never labels its meter 'all models'" {
  cat > "$USAGE_LOG" <<'EOF'
Current week (all models)
████████████                                      24%used
Resets Aug 4, 6pm (Europe/Berlin)
EOF
  render
  [[ "$output" != *"all models:"* ]]
}

@test "a dependency error in the log still short-circuits the usage display" {
  printf 'ERROR: Missing dependency %s\n' "'pexpect'" > "$USAGE_LOG"
  render
  [[ "$output" == *"Usage:"*"Missing dependency"* ]]
  [[ "$output" != *"Fable"* ]]
}
