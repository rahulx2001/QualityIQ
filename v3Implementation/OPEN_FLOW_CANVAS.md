# How to open the interactive flow

## Easiest — open from `v3Implementation/` (any browser)

Double-click or right-click → Open:

**[`flow-viewer.html`](flow-viewer.html)**

Works in Chrome, Safari, Firefox — no Cursor required. Same three tabs: System flow · Question lifecycle · Build roadmap.

---

## Cursor canvas (IDE only)

Cursor **only** runs `.canvas.tsx` files from its managed canvases folder — not from `v3Implementation/`.

## Fastest way (recommended)

1. Press **Cmd+P** (Mac) or **Ctrl+P** (Windows/Linux) — Quick Open
2. Type: **`qualityiq-qubot-flow`**
3. Open **`qualityiq-qubot-flow.canvas.tsx`**
4. Cursor should render it as an **interactive Canvas** beside the chat (not plain code)

If you see raw TypeScript instead of the visual canvas, click the canvas icon in the editor
tab bar, or use the command palette (**Cmd+Shift+P**) and search for **Canvas**.

## Full path (if Quick Open does not find it)

```
/Users/rahulkumarsinghj/.cursor/projects/Users-rahulkumarsinghj-DeveloperFolder-Code/canvases/qualityiq-qubot-flow.canvas.tsx
```

In Cursor: **File → Open File…** and paste that path.

## What you get (3 tabs)

| Tab | Use |
|---|---|
| **System flow** | Click pipeline boxes — NHTSA → DuckDB → ML → backtest → Qubot → product |
| **Question lifecycle** | Pick a sample question, click through Qubot’s 9 stages |
| **Build roadmap** | Phase 0 → launch + Gate G0 + D1–D6 |

## No canvas? Use the static version

Markdown diagrams (no interaction): [`FLOW_OVERVIEW.md`](FLOW_OVERVIEW.md)

Full written guide: [`PROJECT_MASTER_BLUEPRINT.md`](PROJECT_MASTER_BLUEPRINT.md)
