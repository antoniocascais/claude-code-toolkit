# Brief spec

## Fields

| Field | Content |
|---|---|
| `title` | The change as a noun phrase or outcome, not the PR title copied over. 1 line, about 75 characters |
| `subtitle` | One plain sentence: what moves, stops or starts. 1 line, about 130 characters |
| `before`, `after` | Panels, see below |
| `assessment` | Side column, see below |

### Panel

| Field | Content |
|---|---|
| `nodes[]` | `id`, `name`, `purpose`, `state`, `col` (0-3), `row` (0-3). `state`, `col` and `row` default to `unchanged`, 0, 0 |
| `edges[]` | `from`, `to`, `state`, optional `label`, optional `note` (a second line under the label) |
| `groups[]` | `label`, `nodes` (ids), `state`. A dashed frame; use one only when the boundary means something |
| `caption` | `text`, `state`. One sentence on what this panel means for people. 1 line, about 80 characters |

`before` may hold only a `caption` when nothing existed ("No check existed: commands ran directly."). `after` needs nodes.

### State

| State | Colour | Allowed in | Meaning |
|---|---|---|---|
| `unchanged` | slate | both | Same before and after |
| `removed` | red | before | Goes away, or is the limitation the PR addresses |
| `changed` | blue | after | Added or modified by the PR |
| `improved` | green | after, edges and captions only | Behaviour that is better for someone. Needs evidence, like any benefit |

## Layout

- Cells are shared: a component in both panels keeps the same `id`, `col` and `row`. The renderer rejects a spec that moves one.
- A replacement can take the cell of what it replaces, with a new `id`.
- Put the main flow left to right in row 0. Use row 1 and below for what hangs off it.
- The highest `col` in either panel sets the box width for both. Three columns suit most briefs; four leaves room for about 14 characters per name line.
- Names and purposes wrap to 2 lines at most. Keep purposes to 1 line where you can: the longest one makes every box taller, and the brief should stay short on the page.
- A `label` works only between nodes in the same row. The arrow then runs below the row, which suits responses and return paths. Elsewhere, put the meaning in the node's `purpose`.
- An edge can't pass through a node. When the renderer reports one, move a node.

## Assessment

| Field | Content |
|---|---|
| `impact` | 1 to 3 short statements on what gets better or different |
| `risks` | 1 to 3 short statements on what could go wrong |
| `level` | One of the levels below |
| `scope` | Who or what could be affected, in everyday language |

| Level | Use when |
|---|---|
| `low` | Localised, limited impact, easily reversible |
| `medium` | Meaningful behaviour change, or a new dependency |
| `high` | Could cause an outage, a security regression or a data integrity problem |
| `critical` | Widespread or potentially irreversible consequences |
| `unknown` | Not enough evidence to say |

- Rate the change as merged, not the quality of its code.
- Between two levels, pick the higher and say why in `risks`.
- Prefer `unknown` to a guess. A confident wrong level is worse than an honest gap.
- No numeric scores, no review instructions ("check the retry logic"), no hoped-for benefits stated as facts.
- If the PR has no real risk beyond being wrong, say what being wrong would look like: "A mistake here would delay the nightly report."
