#!/usr/bin/env python3
"""Review Claude Code auto-memory: dump the model, check drift, or serve a review page."""
import argparse
import json
import re
import secrets
import sys
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ASSET = Path(__file__).resolve().parent.parent / "assets" / "review.html"
LINK = re.compile(r"^- \[[^\]]*\]\(([^)]+)\)")


def utc(ts=None):
    return datetime.fromtimestamp(ts, timezone.utc) if ts else datetime.now(timezone.utc)


def parse_memory(text):
    """Minimal frontmatter parser: top-level key: value plus one nested metadata block."""
    meta = {}
    if not text.startswith("---\n"):
        return meta, text
    head, sep, body = text[4:].partition("\n---")
    if not sep:
        return meta, text
    body = body.lstrip("\n")
    nested = False
    for line in head.splitlines():
        m = re.match(r"^(\s*)([\w-]+):\s*(.*)$", line)
        if not m:
            continue
        indent, key, val = m.groups()
        val = re.sub(r"\s+#.*$", "", val).strip().strip("\"'")
        if not indent:
            nested = key == "metadata" and not val
            if not nested:
                meta[key] = val
        elif nested:
            meta[key] = val
    return meta, body


def load(memory_dir):
    index = memory_dir / "MEMORY.md"
    if not index.exists():
        sys.exit(f"error: {index} does not exist")
    raw = index.read_bytes()
    lines = raw.decode("utf-8", "replace").splitlines()
    linked = [m.group(1) for m in map(LINK.match, lines) if m]
    files = sorted(p for p in memory_dir.glob("*.md") if p.name != "MEMORY.md")
    memories = []
    for p in files:
        meta, body = parse_memory(p.read_text("utf-8", "replace"))
        memories.append({
            "file": p.name,
            "name": meta.get("name") or p.stem,
            "description": meta.get("description", ""),
            "type": meta.get("type") or "unknown",
            "modified": meta.get("modified") or utc(p.stat().st_mtime).isoformat(),
            "indexed": p.name in linked,
            "body": body,
        })
    names = {p.name for p in files}
    return {
        "memory_dir": str(memory_dir),
        "generated_at": utc().isoformat(),
        "index_lines": len(lines),
        "index_bytes": len(raw),
        "memories": memories,
        "drift": {
            "unindexed": [m["file"] for m in memories if not m["indexed"]],
            "dangling": [f for f in linked if f not in names],
        },
    }


def check(model):
    problems = [f"unindexed: {f}" for f in model["drift"]["unindexed"]]
    problems += [f"dangling index line: {f}" for f in model["drift"]["dangling"]]
    if model["index_lines"] > 200:
        problems.append(f"MEMORY.md has {model['index_lines']} lines (limit 200)")
    if model["index_bytes"] > 25 * 1024:
        problems.append(f"MEMORY.md is {model['index_bytes']} bytes (limit 25600)")
    return problems


def make_handler(model, page, token, done):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body=b"", ctype="text/html; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path != f"/{token}/":
                return self.reply(404)
            self.reply(200, page)

        def do_POST(self):
            ctype = self.headers.get("Content-Type", "").split(";")[0].strip()
            if self.path != f"/{token}/submit" or ctype != "application/json":
                return self.reply(404)
            try:
                data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                done["report"] = build_report(model, data)
            except (ValueError, TypeError, AttributeError):
                return self.reply(400, b"bad report")
            self.reply(200, b"Saved, you can close this tab.", "text/plain; charset=utf-8")
            done["event"].set()

        def log_message(self, *args):
            pass

    return Handler


def build_report(model, data):
    names = {m["file"]: m["name"] for m in model["memories"]}
    items = []
    for it in data.get("items", []):
        remove, comment = bool(it.get("remove")), str(it.get("comment", "")).strip()
        if it.get("file") in names and (remove or comment):
            items.append({"file": it["file"], "name": names[it["file"]], "remove": remove, "comment": comment})
    return {
        "memory_dir": model["memory_dir"],
        "generated_at": model["generated_at"],
        "submitted_at": utc().isoformat(),
        "items": items,
        "general_comment": str(data.get("general_comment", "")).strip(),
        "drift": model["drift"],
    }


def serve(model, args):
    memory_dir = Path(model["memory_dir"])
    report_path = Path(args.report) if args.report else (
        Path.home() / ".claude" / "memory-reviews" / memory_dir.parent.name
        / f"{utc().strftime('%Y%m%dT%H%M%SZ')}.json")
    token = secrets.token_urlsafe(16)
    # "</" would let a memory body close the script tag.
    blob = json.dumps(model).replace("</", "<\\/")
    page = ASSET.read_text("utf-8").replace("__MODEL__", blob).encode()
    done = {"event": threading.Event()}
    server = HTTPServer(("127.0.0.1", 0), make_handler(model, page, token, done))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/{token}/"
    print(f"URL: {url}", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    if not done["event"].wait(args.timeout):
        server.shutdown()
        print("error: timed out waiting for submit", file=sys.stderr)
        return 2
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(done["report"], indent=2) + "\n")
    server.shutdown()
    print(f"REPORT: {report_path}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["dump", "check", "serve"])
    ap.add_argument("--memory-dir", required=True)
    ap.add_argument("--report")
    ap.add_argument("--timeout", type=int, default=7200)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    model = load(Path(args.memory_dir).expanduser().resolve())
    if args.command == "dump":
        print(json.dumps(model, indent=2))
        return 0
    if args.command == "check":
        problems = check(model)
        print("\n".join(problems) if problems else "ok")
        return 1 if problems else 0
    return serve(model, args)


if __name__ == "__main__":
    sys.exit(main())
