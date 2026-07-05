# QualityIQ

<p align="center">
  <a href="assets/rootskew-intro.mp4">
    <img src="assets/rootskew-intro.gif" width="540" alt="RootSkew intro — pixel marquee animation" />
  </a>
</p>

<p align="center">
  <sub>▶ <a href="assets/rootskew-intro.mp4">Watch in HD (MP4)</a></sub>
</p>

<p align="center">
  <strong>RootSkew</strong> — flag vehicle defects before the official recall.
</p>

QualityIQ is an AI product quality intelligence platform built on real NHTSA complaint and recall data. **Qubot** is the grounded analytics agent that answers plain-English questions over the NHTSA warehouse — the database computes, the LLM narrates.

## What's in this repo

| Area | Description |
|---|---|
| `src/` | FastAPI backend, agents, knowledge graph, ML runtime, NLP pipeline |
| `dashboard/` | React analytics console (Vite) |
| `v2/` | NHTSA ingestion notebooks and cached complaint/recall data |
| `scripts/` | Data generation, EDA, agent seeding, ML artifact export |
| `tests/` | API and ML runtime tests |
| `docs/` | Architecture, PRD, and design docs |
| `readmefile20/` | 20-week phased implementation plan |
| `v3Implementation/` | Qubot v3 spec, PRD, and master blueprint |
| `src/qubot/` | Qubot grounded analytics agent (CLI, digest, eval) |
| `eval/qubot/` | Offline/live eval harness and ship gates |
| `context/` | Versioned context packs (schemas, routing, semantics) |

The marketing **product website** (`product-website/`) ships pre-built dashboard assets; rebuild with `cd dashboard && npm run build`.

## Quick start

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add CLAUDE_API_KEY and DASHBOARD_API_KEY
uvicorn src.api.main:app --reload --port 8000
```

### Dashboard

Run the API first on port **8000**, then the Vite dev server on **8787** (proxies `/api` → `:8000`):

```bash
# terminal 1
uvicorn src.api.main:app --reload --port 8000

# terminal 2
cd dashboard
npm install
npm run dev    # http://127.0.0.1:8787 — omnibox calls POST /api/ask via proxy
```

Set `VITE_API_BASE` at build time when the static bundle is served from a host that does not proxy to the API.

### Qubot CLI

```bash
make qubot-db          # build data/nhtsa.duckdb from v2 cache
make context-check     # schema drift lint
make eval              # offline eval (72 cases, N=3)
make gates             # ship gates vs baseline
make ask Q="what is spiking this month"
```

### Infrastructure (optional)

```bash
docker compose up -d              # Qubot API on :8000 (default)
docker compose --profile legacy up -d   # Postgres + pgvector, MinIO
```

## Core principles

- **DB computes, LLM narrates** — every number is retrieved from DuckDB/Postgres, never invented by the model.
- **Cited, verifiable answers** — Qubot routes questions to pre-built retrievers and playbooks.
- **Real NHTSA data** — complaints, recalls, clusters, severity, and backtest moat over `v2/data/`.

## Docs

- [Qubot PRD](v3Implementation/qubot_prd.md)
- [Qubot v3 build spec](v3Implementation/qubot_extension_v3.md)
- [Offline eval results](docs/qubot_eval.md)
- [Architecture](docs/ARCHITECTURE.md)
- [20-week build plan index](readmefile20/00_INDEX.md)