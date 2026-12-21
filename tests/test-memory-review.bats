#!/usr/bin/env bats
# Tests for skills/memory-review/scripts/review.py

SCRIPT="$BATS_TEST_DIRNAME/../skills/memory-review/scripts/review.py"

setup() {
  MEM="$BATS_TEST_TMPDIR/proj/memory"
  mkdir -p "$MEM"
  cat > "$MEM/full.md" <<'EOM'
---
name: full-one
description: "has everything"
metadata:
  node_type: memory
  type: feedback
  originSessionId: abc
  modified: 2026-09-25T12:38:28.224Z
---
Body of full.
EOM
  cat > "$MEM/nomod.md" <<'EOM'
---
name: no-modified
description: no modified field
metadata:
  type: project
---
Body of nomod.
EOM
  printf 'no frontmatter here\n' > "$MEM/orphan.md"
  cat > "$MEM/MEMORY.md" <<'EOM'
- [Full](full.md) — hook
- [NoMod](nomod.md) — hook
- [Gone](missing.md) — hook
EOM
}

@test "dump returns types, mtime fallback and drift" {
  run python3 "$SCRIPT" dump --memory-dir "$MEM"
  [ "$status" -eq 0 ]
  echo "$output" | python3 -c '
import json, sys
d = json.load(sys.stdin)
m = {x["file"]: x for x in d["memories"]}
assert m["full.md"]["type"] == "feedback"
assert m["full.md"]["modified"] == "2026-09-25T12:38:28.224Z"
assert m["nomod.md"]["type"] == "project"
assert m["nomod.md"]["modified"].startswith("20")
assert m["orphan.md"]["type"] == "unknown"
assert d["drift"] == {"unindexed": ["orphan.md"], "dangling": ["missing.md"]}
assert d["index_lines"] == 3
'
}

@test "dump fails without MEMORY.md" {
  rm "$MEM/MEMORY.md"
  run python3 "$SCRIPT" dump --memory-dir "$MEM"
  [ "$status" -eq 1 ]
  [[ "$output" == *"MEMORY.md"* ]]
}

@test "check exits 1 on drift and 0 on a clean dir" {
  run python3 "$SCRIPT" check --memory-dir "$MEM"
  [ "$status" -eq 1 ]
  rm "$MEM/orphan.md"
  sed -i '/missing.md/d' "$MEM/MEMORY.md"
  run python3 "$SCRIPT" check --memory-dir "$MEM"
  [ "$status" -eq 0 ]
}

@test "serve rejects a wrong token and writes the report on submit" {
  out="$BATS_TEST_TMPDIR/out.txt"
  report="$BATS_TEST_TMPDIR/report.json"
  python3 "$SCRIPT" serve --memory-dir "$MEM" --no-browser --timeout 20 --report "$report" > "$out" &
  pid=$!
  for _ in $(seq 50); do grep -q '^URL: ' "$out" && break; sleep 0.1; done
  url=$(sed -n 's/^URL: //p' "$out")
  body='{"items":[{"file":"full.md","remove":true,"comment":""},{"file":"nomod.md","remove":false,"comment":""}],"general_comment":"hi"}'

  run curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d "$body" "${url%/*/}/wrong/submit"
  [ "$output" = "404" ]
  run curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d "$body" "${url}submit"
  [ "$output" = "200" ]

  wait "$pid"
  tail -n1 "$out" | grep -q "^REPORT: $report$"
  python3 -c '
import json, sys
r = json.load(open(sys.argv[1]))
assert [i["file"] for i in r["items"]] == ["full.md"]
assert r["items"][0] == {"file": "full.md", "name": "full-one", "remove": True, "comment": ""}
assert r["general_comment"] == "hi"
assert r["drift"]["dangling"] == ["missing.md"]
assert r["submitted_at"] and r["generated_at"]
' "$report"
}
