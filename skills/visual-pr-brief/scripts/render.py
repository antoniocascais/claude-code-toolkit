#!/usr/bin/env python3
"""Draw a Visual PR Brief. JSON spec on stdin, <out>.svg and <out>.png written.

Usage: render.py OUT_PREFIX < spec.json
Exit 2 with one problem per line on stderr when the spec can't be drawn cleanly.
"""
import base64
import io
import json
import os
import subprocess
import sys
from html import escape

from fontTools import subset
from fontTools.ttLib import TTFont

FONT_FILES = {
    500: "/usr/share/fonts/inter/Inter-Medium.otf",
    600: "/usr/share/fonts/inter/Inter-SemiBold.otf",
    700: "/usr/share/fonts/inter/Inter-Bold.otf",
}

INK, BODY, MUTED = "#0F172A", "#334155", "#475569"
EYEBROW, RULE = "#64748B", "#CBD5E1"
# state: (fill, stroke, strong text, line)
STATES = {
    "unchanged": ("#F8FAFC", "#CBD5E1", "#334155", "#64748B"),
    "changed": ("#DBEAFE", "#60A5FA", "#1D4ED8", "#2563EB"),
    "removed": ("#FFF1F2", "#FB7185", "#9F1239", "#E11D48"),
    "improved": (None, None, "#047857", "#047857"),
}
GROUP_STYLE = {  # fill, stroke
    "unchanged": ("#F1F5F9", "#CBD5E1"),
    "changed": ("#EFF6FF", "#93C5FD"),
    "removed": ("#FFF5F5", "#FDA4AF"),
}
LEGEND = {
    "unchanged": "Unchanged",
    "changed": "Added / changed",
    "removed": "Removed / limitation",
    "improved": "Improved behaviour",
}
PANEL_STATES = {
    "before": {"unchanged", "removed"},
    "after": {"unchanged", "changed", "improved"},
}
# Risk stays in the amber family at every level; intensity carries the severity.
RISK = {  # fill, stroke, text, dash
    "unknown": ("#FFFFFF", "#D97706", "#92400E", "6 5"),
    "low": ("#FFFBEB", "#FDE68A", "#92400E", None),
    "medium": ("#FEF3C7", "#FEF3C7", "#92400E", None),
    "high": ("#F59E0B", "#F59E0B", "#451A03", None),
    "critical": ("#92400E", "#92400E", "#FFFFFF", None),
}

WIDTH, PANEL_X, PANEL_R = 1360, 40, 1320
INNER_X, INNER_W, COL_GAP = 72, 1216, 56
MAX_COLS, MAX_NODE_W = 4, 480
ROW_GAP, GROUP_PAD, GROUP_HEAD = 40, 20, 60
LANE_DROP = 50
# GitHub shows a pasted image at its pixel size, so this is the size readers get.
PNG_WIDTH = 700

problems = []


def problem(msg):
    if msg not in problems:
        problems.append(msg)


def bail_on_problems():
    if problems:
        print("\n".join(f"- {p}" for p in problems), file=sys.stderr)
        sys.exit(2)


# ---------------------------------------------------------------- text

class Fonts:
    def __init__(self):
        self.metrics = {}
        for weight, path in FONT_FILES.items():
            font = TTFont(path)
            self.metrics[weight] = (font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm)
        self.used = {w: set() for w in FONT_FILES}

    def width(self, text, size, weight, spacing=0):
        cmap, hmtx, upm = self.metrics[weight]
        total = 0
        for ch in text:
            glyph = cmap.get(ord(ch))
            if glyph is None:
                problem(f"character {ch!r} in {text!r} is not in the Inter font; replace it")
                continue
            total += hmtx[glyph][0]
        return total * size / upm + spacing * len(text)

    def css(self):
        rules = []
        for weight, chars in self.used.items():
            if not chars:
                continue
            opts = subset.Options(flavor="woff2", layout_features=["kern", "calt", "ccmp"])
            font = subset.load_font(FONT_FILES[weight], opts)
            sub = subset.Subsetter(opts)
            sub.populate(unicodes=[ord(c) for c in chars])
            sub.subset(font)
            buf = io.BytesIO()
            subset.save_font(font, buf, opts)
            data = base64.b64encode(buf.getvalue()).decode()
            rules.append(
                f"@font-face{{font-family:Inter;font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2')}}"
            )
        return "".join(rules)


fonts = Fonts()


def wrap(text, size, weight, max_w, max_lines, what):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if fonts.width(trial, size, weight) <= max_w:
            line = trial
            continue
        if line:
            lines.append(line)
            line = ""
        # Identifiers have no spaces; let them break after - _ / . instead.
        while fonts.width(word, size, weight) > max_w:
            cut = next((i for i in range(len(word) - 1, 0, -1)
                        if word[i - 1] in "-_/." and fonts.width(word[:i], size, weight) <= max_w), None)
            if cut is None:
                problem(f"{what}: {word!r} is too wide for its box; shorten it or use fewer columns")
                return [word]
            lines.append(word[:cut])
            word = word[cut:]
        line = word
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        problem(f"{what}: {text!r} needs {len(lines)} lines, the limit is {max_lines}; shorten it")
    return lines


class Canvas:
    def __init__(self):
        self.parts = []

    def text(self, x, y, s, size, weight, fill, anchor="start", spacing=0):
        fonts.width(s, size, weight)
        fonts.used[weight].update(s)
        extra = f' letter-spacing="{spacing}"' if spacing else ""
        if anchor != "start":
            extra += f' text-anchor="{anchor}"'
        self.parts.append(
            f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}"{extra}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill, stroke, r=12, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="2"{d}/>')

    def line(self, x1, y1, x2, y2, stroke=RULE, width=2):
        self.parts.append(
            f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" stroke="{stroke}" stroke-width="{width}"/>')

    def arrow(self, pts, stroke):
        d = "M" + "L".join(f"{x:g} {y:g}" for x, y in pts)
        (px, py), (x, y) = pts[-2], pts[-1]
        ux, uy = (x > px) - (x < px), (y > py) - (y < py)
        ax, ay, s, h = x - 14 * ux, y - 14 * uy, 7 * uy, 7 * ux
        d += f"M{ax - s:g} {ay - h:g}L{x:g} {y:g}L{ax + s:g} {ay + h:g}"
        self.parts.append(
            f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="3" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')


# ---------------------------------------------------------------- spec

def check_text(obj, key, where, required=True):
    val = obj.get(key)
    if val is None and not required:
        return
    if not isinstance(val, str) or not val.strip():
        problem(f"{where}: {key!r} must be non-empty text")
        obj[key] = "?"
    else:
        obj[key] = " ".join(val.split())


def check_keys(obj, allowed, where):
    if not isinstance(obj, dict):
        problem(f"{where}: must be an object")
        bail_on_problems()
    for key in obj:
        if key not in allowed:
            problem(f"{where}: unknown field {key!r} (allowed: {', '.join(sorted(allowed))})")


def check_list(obj, key, where):
    val = obj.setdefault(key, [])
    if not isinstance(val, list):
        problem(f"{where}: {key!r} must be a list")
        bail_on_problems()
    return val


def check_state(obj, panel, where, allow_improved=True):
    state = obj.setdefault("state", "unchanged")
    allowed = PANEL_STATES[panel] - (set() if allow_improved else {"improved"})
    if state not in allowed:
        problem(f"{where}: state {state!r} not allowed in {panel!r} (use {', '.join(sorted(allowed))})")
        bail_on_problems()


def validate(spec):
    check_keys(spec, {"category", "title", "subtitle", "before", "after", "assessment"}, "spec")
    for key in ("category", "title", "subtitle"):
        check_text(spec, key, "spec")

    for name in ("before", "after"):
        panel = spec.setdefault(name, {})
        check_keys(panel, {"nodes", "edges", "groups", "caption"}, name)
        nodes = check_list(panel, "nodes", name)
        ids, cells = set(), {}
        for i, n in enumerate(nodes):
            check_keys(n, {"id", "name", "purpose", "state", "col", "row"}, f"{name}.nodes[{i}]")
            for key in ("id", "name", "purpose"):
                check_text(n, key, f"{name}.nodes[{i}]")
            where = f"{name} node {n['id']!r}"
            check_state(n, name, where, allow_improved=False)
            for key, limit in (("col", MAX_COLS), ("row", 4)):
                v = n.setdefault(key, 0)
                if type(v) is not int or not 0 <= v < limit:
                    problem(f"{where}: {key!r} must be an integer from 0 to {limit - 1}")
                    bail_on_problems()
            if n["id"] in ids:
                problem(f"{where}: duplicate id")
            ids.add(n["id"])
            cell = (n["col"], n["row"])
            if cell in cells:
                problem(f"{where}: shares cell col {cell[0]}, row {cell[1]} with {cells[cell]!r}")
            cells[cell] = n["id"]
        for i, e in enumerate(check_list(panel, "edges", name)):
            check_keys(e, {"from", "to", "state", "label", "note"}, f"{name}.edges[{i}]")
            where = f"{name} edge {e.get('from')!r} -> {e.get('to')!r}"
            check_state(e, name, where)
            for key in ("label", "note"):
                check_text(e, key, where, required=False)
            if e.get("note") and not e.get("label"):
                problem(f"{where}: 'note' needs a 'label'")
            for end in ("from", "to"):
                if e.get(end) not in ids:
                    problem(f"{where}: {end!r} is not a node in {name!r}")
            if e.get("from") == e.get("to"):
                problem(f"{where}: self-loops are not supported")
        for i, g in enumerate(check_list(panel, "groups", name)):
            check_keys(g, {"label", "nodes", "state"}, f"{name}.groups[{i}]")
            check_text(g, "label", f"{name}.groups[{i}]")
            check_state(g, name, f"{name} group {g['label']!r}", allow_improved=False)
            members = check_list(g, "nodes", f"{name}.groups[{i}]")
            if not members or any(m not in ids for m in members):
                problem(f"{name} group {g['label']!r}: 'nodes' must list ids from {name!r}")
        if panel.get("caption") is not None:
            check_keys(panel["caption"], {"text", "state"}, f"{name}.caption")
            check_text(panel["caption"], "text", f"{name}.caption")
            check_state(panel["caption"], name, f"{name}.caption")
        if not nodes and not panel.get("caption"):
            problem(f"{name}: needs nodes, or at least a caption saying what the situation is")

    if not spec["after"]["nodes"]:
        problem("after: needs at least one node")

    before = {n["id"]: n for n in spec["before"]["nodes"]}
    for n in spec["after"]["nodes"]:
        b = before.get(n["id"])
        if b and (b["col"], b["row"]) != (n["col"], n["row"]):
            problem(f"node {n['id']!r} moves from col {b['col']}, row {b['row']} to col {n['col']}, "
                    f"row {n['row']}; a component in both panels must keep its cell")
        if b and n["state"] == b["state"] == "unchanged" and (b["name"], b["purpose"]) != (n["name"], n["purpose"]):
            problem(f"node {n['id']!r} is 'unchanged' but its name or purpose differs between panels")

    a = spec.setdefault("assessment", {})
    check_keys(a, {"impact", "risks", "level", "scope"}, "assessment")
    check_text(a, "scope", "assessment")
    for key in ("impact", "risks"):
        items = check_list(a, key, "assessment")
        if not 1 <= len(items) <= 3 or not all(isinstance(s, str) and s.strip() for s in items):
            problem(f"assessment: {key!r} must be 1 to 3 short statements")
    if a.get("level") not in RISK:
        problem(f"assessment: 'level' must be one of {', '.join(RISK)}")
    bail_on_problems()


# ---------------------------------------------------------------- layout

class Grid:
    """Column geometry and node height, shared by both panels so cells line up."""

    def __init__(self, spec):
        nodes = spec["before"]["nodes"] + spec["after"]["nodes"]
        self.cols = max(n["col"] for n in nodes) + 1
        self.w = min(MAX_NODE_W, (INNER_W - (self.cols - 1) * COL_GAP) / self.cols)
        self.gap = (INNER_W - self.cols * self.w) / (self.cols - 1) if self.cols > 1 else 0
        self.x0 = INNER_X if self.cols > 1 else INNER_X + (INNER_W - self.w) / 2
        self.h = 96
        for n in nodes:
            n["_name"] = wrap(n["name"], 26, 600, self.w - 32, 2, f"node {n['id']!r} name")
            n["_purpose"] = wrap(n["purpose"], 22, 500, self.w - 32, 2, f"node {n['id']!r} purpose")
            self.h = max(self.h, 96 + 31 * (len(n["_name"]) - 1) + 28 * (len(n["_purpose"]) - 1))

    def x(self, col):
        return self.x0 + col * (self.w + self.gap)


def seg_hits(p, q, box, pad=0):
    x, y, w, h = box
    return (min(p[0], q[0]) < x + w + pad and max(p[0], q[0]) > x - pad
            and min(p[1], q[1]) < y + h + pad and max(p[1], q[1]) > y - pad)


def share_line(p, q, r, t):
    """True when two axis-aligned segments overlap along their length, not just cross."""
    for along, fixed in ((0, 1), (1, 0)):
        if p[fixed] == q[fixed] and r[fixed] == t[fixed] and abs(p[fixed] - r[fixed]) < 4:
            lo = max(min(p[along], q[along]), min(r[along], t[along]))
            hi = min(max(p[along], q[along]), max(r[along], t[along]))
            return hi - lo > 1
    return False


def boxes_hit(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def lane_height(edge):
    return LANE_DROP + (36 if edge.get("label") else 0) + (31 if edge.get("note") else 0)


class Panel:
    def __init__(self, name, data, grid, top):
        self.name, self.data, self.grid, self.top = name, data, grid, top
        self.nodes = {n["id"]: n for n in data["nodes"]}
        self.cells = {(n["col"], n["row"]) for n in data["nodes"]}
        self.rows = max((n["row"] for n in data["nodes"]), default=-1) + 1
        self.labels = []
        self.place()
        self.route()

    def is_lane(self, e):
        a, b = self.nodes[e["from"]], self.nodes[e["to"]]
        if a["row"] != b["row"]:
            return False
        lo, hi = sorted((a["col"], b["col"]))
        blocked = any((c, a["row"]) in self.cells for c in range(lo + 1, hi))
        # Of a request/response pair, the leftward edge takes the lane.
        paired = b["col"] < a["col"] and any(
            o["from"] == e["to"] and o["to"] == e["from"] for o in self.data["edges"])
        return blocked or paired or bool(e.get("label"))

    def span(self, e):
        return sorted((self.nodes[e["from"]]["col"], self.nodes[e["to"]]["col"]))

    def group_bounds(self, g):
        cs = [self.nodes[m]["col"] for m in g["nodes"]]
        rs = [self.nodes[m]["row"] for m in g["nodes"]]
        return min(cs), max(cs), min(rs), max(rs)

    def place(self):
        """Assign y to every row, leaving space for lanes and group frames."""
        g = self.grid
        groups = self.data["groups"]
        bounds = [self.group_bounds(x) for x in groups]
        for grp, (c0, c1, r0, r1) in zip(groups, bounds):
            for n in self.nodes.values():
                if c0 <= n["col"] <= c1 and r0 <= n["row"] <= r1 and n["id"] not in grp["nodes"]:
                    problem(f"{self.name} group {grp['label']!r} would enclose {n['id']!r}, which is not in it")
        for i, a in enumerate(bounds):
            for b in bounds[i + 1:]:
                if a[0] <= b[1] and b[0] <= a[1] and a[2] <= b[3] and b[2] <= a[3]:
                    problem(f"{self.name}: groups must not overlap")

        # Narrow lanes go first so wider ones nest around them instead of crossing.
        self.lanes = {}
        lanes = [e for e in self.data["edges"] if self.is_lane(e)]
        for e in sorted(lanes, key=lambda e: self.span(e)[1] - self.span(e)[0]):
            stack = self.lanes.setdefault(self.nodes[e["from"]]["row"], [])
            depth = level = 0
            lo, hi = self.span(e)
            for other, d, lv in stack:
                olo, ohi = self.span(other)
                if lo < ohi and olo < hi:
                    depth, level = max(depth, d + lane_height(other)), max(level, lv + 1)
            stack.append((e, depth, level))

        # A group frame in the top-left would swallow the panel heading.
        head = 80 + (56 if any(b[0] == 0 and b[2] == 0 for b in bounds) else 0)
        self.row_y = []
        y = self.top + head
        lane_bottom = 0
        for r in range(self.rows):
            self.row_y.append(y)
            bottom = y + g.h
            gap = ROW_GAP
            gap += GROUP_PAD if any(b[3] == r for b in bounds) else 0
            gap += GROUP_HEAD if any(b[2] == r + 1 for b in bounds) else 0
            for e, depth, _ in self.lanes.get(r, []):
                need = depth + lane_height(e)
                lane_bottom = max(lane_bottom, bottom + need)
                lo, hi = self.span(e)
                if any((c, r + 1) in self.cells for c in range(lo, hi + 1)):
                    gap = max(gap, need + 24 + (GROUP_HEAD if any(b[2] == r + 1 for b in bounds) else 0))
            y = bottom + gap
        content = self.row_y[-1] + g.h if self.rows else self.top + 56
        group_bottom = max((self.row_y[b[3]] + g.h + GROUP_PAD for b in bounds), default=0)
        content = max(content, group_bottom, lane_bottom)
        self.caption_y = None
        if self.data.get("caption"):
            self.caption_lines = wrap(self.data["caption"]["text"], 24, 500, INNER_W, 2, f"{self.name} caption")
            self.caption_y = content + 40
            self.bottom = self.caption_y + 30 * (len(self.caption_lines) - 1) + 28
        else:
            self.bottom = content + (20 if group_bottom == content else 36)

        for n in self.nodes.values():
            n["_box"] = (g.x(n["col"]), self.row_y[n["row"]], g.w, g.h)

        self.frames = []
        for grp, (c0, c1, r0, r1) in zip(groups, bounds):
            x = g.x(c0) - GROUP_PAD
            top = self.row_y[r0] - GROUP_HEAD
            w = g.x(c1) + g.w + GROUP_PAD - x
            if fonts.width(grp["label"].upper(), 20, 600, 1.5) > w - 24:
                problem(f"{self.name} group label {grp['label']!r} is wider than its frame; shorten it")
            self.frames.append((grp, (x, top, w, self.row_y[r1] + g.h + GROUP_PAD - top)))

    def lane_x(self, node, other, level):
        """Where a lane meets the node's bottom side, clear of whatever else attaches there."""
        inward = 1 if other["col"] > node["col"] else -1
        busy = False
        for e in self.data["edges"]:
            if node["id"] not in (e["from"], e["to"]):
                continue
            peer = self.nodes[e["to"] if e["from"] == node["id"] else e["from"]]
            if peer["row"] > node["row"] and peer["col"] == node["col"]:
                busy = True
            if self.is_lane(e) and (peer["col"] - node["col"]) * inward < 0:
                busy = True
        x, _, w, _ = node["_box"]
        return x + w / 2 + inward * w * ((0.25 if busy else 0) - 0.08 * level)

    def port(self, node, peer):
        """(y, rank) where a diagonal edge meets the node's side, clear of its other edges."""
        side = peer["col"] > node["col"]
        down = 1 if peer["row"] > node["row"] else -1
        same_way, others = [], 0
        for e in self.data["edges"]:
            if node["id"] not in (e["from"], e["to"]) or self.is_lane(e):
                continue
            p = self.nodes[e["to"] if e["from"] == node["id"] else e["from"]]
            if p["col"] == node["col"] or (p["col"] > node["col"]) != side:
                continue
            if (p["row"] - node["row"]) * down > 0:
                same_way.append((abs(p["row"] - node["row"]), p["id"]))
            else:
                others += 1
        same_way = sorted(set(same_way))
        rank = same_way.index((abs(peer["row"] - node["row"]), peer["id"]))
        _, y, _, h = node["_box"]
        if not others and len(same_way) == 1:
            return y + h / 2, 0
        return y + h / 2 + down * (h / 2) * (rank + 1) / (len(same_way) + 1), rank

    def elbow(self, a, b):
        """Points for an edge that changes both row and column."""
        ax, ay, w, h = a["_box"]
        bx, by, _, _ = b["_box"]
        right, down = b["col"] > a["col"], b["row"] > a["row"]
        side_a, side_b = (ax + w, bx - 4) if right else (ax, bx + w + 4)
        if abs(a["col"] - b["col"]) == 1:
            (ya, rank_a), (yb, rank_b) = self.port(a, b), self.port(b, a)
            # Longer edges turn earlier when fanning out and later when fanning in: no crossings.
            mid = (side_a + side_b) / 2 + (1 if right else -1) * 10 * (rank_b - rank_a)
            return [(side_a, ya), (mid, ya), (mid, yb), (side_b, yb)]
        across = [(side_a, ay + h / 2), (bx + w / 2, ay + h / 2), (bx + w / 2, by - 4 if down else by + h + 4)]
        along = [(ax + w / 2, ay + h if down else ay), (ax + w / 2, by + h / 2), (side_b, by + h / 2)]
        for pts in (across, along):
            if not self.crosses_node(pts, a, b):
                return pts
        return across

    def crosses_node(self, pts, a, b):
        for p, q in zip(pts, pts[1:]):
            for n in self.nodes.values():
                if n is not a and n is not b and seg_hits(p, q, n["_box"], 4):
                    return n
        return None

    def route(self):
        self.paths = []
        lanes = {id(e): (d, lv) for row in self.lanes.values() for e, d, lv in row}
        for e in self.data["edges"]:
            a, b = self.nodes[e["from"]], self.nodes[e["to"]]
            ax, ay, w, h = a["_box"]
            bx, by, _, _ = b["_box"]
            where = f"{self.name} edge {e['from']!r} -> {e['to']!r}"
            if e.get("label") and id(e) not in lanes:
                problem(f"{where}: only edges between nodes in the same row can carry a label; "
                        f"put the meaning in the node's purpose")
            if id(e) in lanes:
                depth, level = lanes[id(e)]
                y = ay + h + depth + LANE_DROP
                x1, x2 = self.lane_x(a, b, level), self.lane_x(b, a, level)
                pts = [(x1, ay + h), (x1, y), (x2, y), (x2, by + h + 4)]
                if e.get("label"):
                    mid = (x1 + x2) / 2
                    lines = [(e["label"], 24, 600, STATES[e["state"]][2], y + 36)]
                    if e.get("note"):
                        lines.append((e["note"], 22, 500, MUTED, y + 66))
                    for text, size, weight, fill, ty in lines:
                        tw = fonts.width(text, size, weight)
                        box = (mid - tw / 2, ty - size * 0.8, tw, size)
                        self.labels.append((text, box, (mid, ty, text, size, weight, fill, "middle")))
            elif a["row"] == b["row"]:
                right = b["col"] > a["col"]
                pts = [(ax + w if right else ax, ay + h / 2), (bx - 4 if right else bx + w + 4, ay + h / 2)]
            elif a["col"] == b["col"]:
                down = b["row"] > a["row"]
                x = ax + w / 2
                if any(o["from"] == e["to"] and o["to"] == e["from"] for o in self.data["edges"]):
                    x += w / 8 if down else -w / 8
                pts = [(x, ay + h if down else ay), (x, by - 4 if down else by + h + 4)]
            else:
                pts = self.elbow(a, b)
            hit = self.crosses_node(pts, a, b)
            if hit:
                problem(f"{where}: would run through {hit['id']!r}; move a node to another cell")
            self.paths.append((e, pts))

        for i, (e, pts) in enumerate(self.paths):
            for o, opts in self.paths[i + 1:]:
                if any(share_line(p, q, r, t) for p, q in zip(pts, pts[1:]) for r, t in zip(opts, opts[1:])):
                    problem(f"{self.name} edges {e['from']!r} -> {e['to']!r} and {o['from']!r} -> {o['to']!r} "
                            f"run on top of each other; move a node to another cell")

        for i, (text, box, _) in enumerate(self.labels):
            for other, obox, _ in self.labels[i + 1:]:
                if boxes_hit(box, obox):
                    problem(f"{self.name} labels {text!r} and {other!r} overlap; shorten them")
            if box[0] < INNER_X or box[0] + box[2] > INNER_X + INNER_W:
                problem(f"{self.name} label {text!r} runs outside the panel; shorten it")
            for n in self.nodes.values():
                if boxes_hit(box, n["_box"]):
                    problem(f"{self.name} label {text!r} overlaps node {n['id']!r}; shorten it")
            for e, pts in self.paths:
                if any(seg_hits(p, q, box, 2) for p, q in zip(pts, pts[1:])):
                    problem(f"{self.name} label {text!r} is crossed by edge {e['from']!r} -> {e['to']!r}")
            for _, frame in self.frames:
                x, y, w, h = frame
                inside = x <= box[0] and box[0] + box[2] <= x + w and y <= box[1] and box[1] + box[3] <= y + h
                if boxes_hit(box, frame) and not inside:
                    problem(f"{self.name} label {text!r} cuts across a group frame; shorten it")

    def draw(self, c):
        c.rect(PANEL_X, self.top, PANEL_R - PANEL_X, self.bottom - self.top, "#FFFFFF", RULE, r=16)
        color = MUTED if self.name == "before" else STATES["changed"][2]
        for grp, (x, y, w, h) in self.frames:
            (fill, stroke), strong = GROUP_STYLE[grp["state"]], STATES[grp["state"]][2]
            c.rect(x, y, w, h, fill, stroke, dash="10 7")
            c.text(x + w / 2, y + 34, grp["label"].upper(), 20, 600, strong, "middle", 1.5)
        c.text(INNER_X, self.top + 46, self.name.upper(), 24, 600, color, spacing=2.5)
        for e, pts in self.paths:
            c.arrow(pts, STATES[e["state"]][3])
        for n in self.nodes.values():
            x, y, w, h = n["_box"]
            fill, stroke, strong, _ = STATES[n["state"]]
            c.rect(x, y, w, h, fill, stroke)
            block = 31 * len(n["_name"]) + 28 * len(n["_purpose"])
            ty = y + (h - block) / 2 + 21
            for line in n["_name"]:
                c.text(x + w / 2, ty, line, 26, 600, strong, "middle")
                ty += 31
            for line in n["_purpose"]:
                c.text(x + w / 2, ty + 1, line, 22, 500, MUTED, "middle")
                ty += 28
        for _, _, args in self.labels:
            c.text(*args)
        if self.caption_y:
            strong = STATES[self.data["caption"]["state"]][2]
            for i, line in enumerate(self.caption_lines):
                c.text(WIDTH / 2, self.caption_y + 30 * i, line, 24, 500, strong, "middle")


def used_states(spec):
    used = set()
    for name in ("before", "after"):
        p = spec[name]
        for item in p["nodes"] + p["edges"] + p["groups"] + ([p["caption"]] if p.get("caption") else []):
            used.add(item["state"])
    return [s for s in LEGEND if s in used]


def draw_brief(spec):
    c = Canvas()
    grid = Grid(spec)

    c.text(48, 58, spec["category"].upper(), 22, 600, EYEBROW, spacing=2.5)
    if fonts.width(spec["category"].upper(), 22, 600, 2.5) > INNER_W:
        problem("category is too long; use two or three words")
    y = 116
    for line in wrap(spec["title"], 50, 700, 1264, 2, "title"):
        c.text(48, y, line, 50, 700, INK)
        y += 58
    y -= 14
    for line in wrap(spec["subtitle"], 26, 500, 1264, 2, "subtitle"):
        c.text(48, y, line, 26, 500, MUTED)
        y += 34

    before = Panel("before", spec["before"], grid, y + 4)
    before.draw(c)
    mid = before.bottom
    c.arrow([(WIDTH / 2, mid + 14), (WIDTH / 2, mid + 47)], EYEBROW)
    after = Panel("after", spec["after"], grid, mid + 64)
    after.draw(c)

    y = after.bottom + 50
    x = 48
    for state in used_states(spec):
        fill, stroke, _, line = STATES[state]
        if fill:
            c.rect(x, y - 18, 22, 22, fill, stroke if state != "unchanged" else "#94A3B8", r=4)
            x += 34
        else:
            c.line(x, y - 7, x + 32, y - 7, line, 4)
            x += 46
        c.text(x, y, LEGEND[state], 22, 500, MUTED)
        x += fonts.width(LEGEND[state], 22, 500) + 90

    a = spec["assessment"]
    y += 32
    c.line(PANEL_X, y, PANEL_R, y)
    c.text(48, y + 46, "CHANGE ASSESSMENT", 22, 600, MUTED, spacing=2.5)
    fill, stroke, ink, dash = RISK[a["level"]]
    label = f"{a['level'].upper()} RISK"
    bw = max(236, fonts.width(label, 22, 600) + 48)
    c.rect(PANEL_R - bw, y + 15, bw, 44, fill, stroke, r=8, dash=dash)
    c.text(PANEL_R - bw / 2, y + 45, label, 22, 600, ink, "middle")

    col_top = y + 78
    bottom = col_top
    for x, key, heading, color in ((48, "impact", "Expected impact", STATES["improved"][2]),
                                   (712, "risks", "Potential risks", "#92400E")):
        c.text(x, col_top + 24, heading, 26, 600, color)
        ty = col_top + 62
        for item in a[key]:
            c.text(x, ty, "•", 24, 500, BODY)
            for line in wrap(" ".join(item.split()), 24, 500, 580, 2, f"assessment {key}"):
                c.text(x + 19, ty, line, 24, 500, BODY)
                ty += 34
        bottom = max(bottom, ty - 34)
    c.line(680, col_top, 680, bottom + 8)

    y = bottom + 26
    c.line(PANEL_X, y, PANEL_R, y)
    c.text(48, y + 36, "Affected scope:", 24, 600, MUTED)
    sx = 48 + fonts.width("Affected scope:", 24, 600) + 24
    y += 36
    for line in wrap(a["scope"], 24, 500, PANEL_R - sx, 2, "assessment scope"):
        c.text(sx, y, line, 24, 500, BODY)
        y += 34
    height = round(y - 34 + 28)
    bail_on_problems()

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="{WIDTH}" height="{height}" font-family="Inter, system-ui, sans-serif">'
        f'<title>{escape(spec["title"])}</title><style>{fonts.css()}</style>'
        f'<rect width="{WIDTH}" height="{height}" fill="#F8FAFC"/>\n'
        + "\n".join(c.parts) + "\n</svg>\n")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    # A failed run must not leave the previous image looking current.
    for path in (f"{out}.svg", f"{out}.png"):
        if os.path.exists(path):
            open(path, "w").close()
    try:
        spec = json.load(sys.stdin)
    except ValueError as err:
        problem(f"spec is not valid JSON: {err}")
        bail_on_problems()
    validate(spec)
    svg = draw_brief(spec)
    with open(f"{out}.svg", "w", encoding="utf-8") as fh:
        fh.write(svg)
    subprocess.run(["rsvg-convert", "--width", str(PNG_WIDTH), "--keep-aspect-ratio",
                    "-o", f"{out}.png", f"{out}.svg"], check=True)


if __name__ == "__main__":
    main()
