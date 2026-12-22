#!/usr/bin/env bats
# Tests for skills/visual-pr-brief (renders in Docker; skipped without a daemon)

SKILL="$BATS_TEST_DIRNAME/../skills/visual-pr-brief"

setup() {
  docker info >/dev/null 2>&1 || skip "docker not available"
  cp "$SKILL/references/examples/async-reports.json" "$BATS_TEST_TMPDIR/brief.json"
}

render() { make --no-print-directory -C "$SKILL" render SPEC="$BATS_TEST_TMPDIR/brief.json"; }

edit() {
  jq "$1" "$BATS_TEST_TMPDIR/brief.json" > "$BATS_TEST_TMPDIR/new.json"
  mv "$BATS_TEST_TMPDIR/new.json" "$BATS_TEST_TMPDIR/brief.json"
}

@test "same spec gives byte-identical SVG and PNG, owned by the caller" {
  render
  first=$(cd "$BATS_TEST_TMPDIR" && sha256sum brief.svg brief.png)
  render
  [ "$first" = "$(cd "$BATS_TEST_TMPDIR" && sha256sum brief.svg brief.png)" ]
  [ -O "$BATS_TEST_TMPDIR/brief.png" ]
}

@test "relative SPEC resolves against the caller's directory" {
  cd "$BATS_TEST_TMPDIR"
  make --no-print-directory -C "$SKILL" render SPEC=brief.json
  [ -s brief.png ]
}

@test "a component that moves between panels is rejected and nothing is written" {
  edit '.after.nodes[0].row = 1'
  run render
  [ "$status" -ne 0 ]
  [[ "$output" == *"'user' moves"* ]]
  [ ! -e "$BATS_TEST_TMPDIR/brief.svg" ]
}

@test "a failed re-render does not leave the previous image readable" {
  render
  [ -s "$BATS_TEST_TMPDIR/brief.png" ]
  edit '.assessment.level = "nope"'
  run render
  [ "$status" -ne 0 ]
  [ ! -s "$BATS_TEST_TMPDIR/brief.png" ]
  [ ! -s "$BATS_TEST_TMPDIR/brief.svg" ]
}

@test "text that cannot fit its box is rejected" {
  edit '.after.nodes[1].name = "Supercalifragilisticexpialidocious"'
  run render
  [ "$status" -ne 0 ]
  [[ "$output" == *"too wide"* ]]
}

@test "an edge through another component is rejected" {
  edit '.after.nodes += [{id:"x", name:"X", purpose:"x", col:0, row:2}, {id:"y", name:"Y", purpose:"y", col:0, row:1}]
        | .after.edges += [{from:"user", to:"x"}]'
  run render
  [ "$status" -ne 0 ]
  [[ "$output" == *"run through 'y'"* ]]
}

@test "markup in PR text is escaped" {
  edit '.title = "Allow <script>alert(1)</script> & friends"'
  render
  ! grep -q '<script>' "$BATS_TEST_TMPDIR/brief.svg"
  grep -q '&lt;script&gt;' "$BATS_TEST_TMPDIR/brief.svg"
}
