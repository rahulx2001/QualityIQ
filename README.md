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
| `qubot_prd.md` | Qubot product requirements |

The marketing **product website** (`product-website/`) is intentionally excluded from this repo.

## Quick start

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add ANTHROPIC_API_KEY
uvicorn src.api.main:app --reload --port 8000
```

### Dashboard

```bash
cd dashboard
npm install
npm run dev
```

### Infrastructure (optional)

```bash
docker compose up -d   # Postgres + pgvector, MinIO
```

## Core principles

- **DB computes, LLM narrates** — every number is retrieved from DuckDB/Postgres, never invented by the model.
- **Cited, verifiable answers** — Qubot routes questions to pre-built retrievers and playbooks.
- **Real NHTSA data** — complaints, recalls, clusters, severity, and backtest moat over `v2/data/`.

## Docs

- [Qubot PRD](qubot_prd.md)
- [Architecture](docs/ARCHITECTURE.md)
- [20-week build plan index](readmefile20/00_INDEX.md)