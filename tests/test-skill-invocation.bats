#!/usr/bin/env bats

@test "manual invocation agrees across shared skill sources and Codex policies" {
  cd "$BATS_TEST_DIRNAME/.."
  python3 - <<'PY'
from pathlib import Path
import subprocess
import yaml

# Read tracked templates so a clean checkout and a configured install agree.
tracked = set(subprocess.check_output(
    ["git", "ls-files", "-z", "skills"]
).decode().split("\0"))
errors = []
for path in sorted(tracked):
    source = Path(path)
    if len(source.parts) != 3 or source.name not in {"SKILL.md", "SKILL.md.example"}:
        continue
    frontmatter = yaml.safe_load(source.read_text().split("---", 2)[1])
    manual = frontmatter.get("disable-model-invocation", False)
    sidecar = source.parent / "agents/openai.yaml"
    data = yaml.safe_load(sidecar.read_text()) if str(sidecar) in tracked else {}
    implicit = data.get("policy", {}).get("allow_implicit_invocation", True)
    if not isinstance(manual, bool) or not isinstance(implicit, bool) or manual == implicit:
        errors.append(f"{source} and {sidecar} disagree on implicit invocation")
if errors:
    raise SystemExit("\n".join(errors))
PY
}

@test "both context entry points require explicit invocation and share one handover workflow" {
  cd "$BATS_TEST_DIRNAME/.."
  python3 - <<'PY'
from pathlib import Path
import yaml

def workflow(path):
    _, header, body = Path(path).read_text().split("---", 2)
    assert yaml.safe_load(header)["disable-model-invocation"] is True, path
    return body.strip().removeprefix('Use `$ARGUMENTS` as the requested topic.').strip()

assert workflow("commands/user/context.md.example") == workflow("skills/user-context/SKILL.md.example")
PY
}
