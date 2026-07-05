# Phase 9 — The Product: API + Dashboard + Deploy + Observability

> Part of **Master Plan v2 — Phase 9 (Weeks 18–19)**

---

## What you will achieve

By the end of this phase you will have:

1. A **FastAPI backend** with 4 clean endpoints serving your real results.
2. A **single polished dashboard page** with four views: alert feed, backtest
   scoreboard, cluster explorer, and AI report viewer.
3. A **Docker container** so anyone can run your project with one command.
4. A **live URL** anyone in the world can open.
5. Basic **observability**: errors go to Sentry, 3–4 key metrics go to Datadog.

Everything you built in Phases 1–8 lives in scripts and a database file.
Phase 9 turns it into a *product* someone can click.

---

## Why this matters

In interviews, "Is it deployed?" is a filter question. Most portfolio
projects die in a notebook. When you answer *"Yes — here is the link, and
here is the dashboard where I watch latency and Claude cost per report"*,
you jump out of the beginner pile.

You are not learning "web development." You are learning the **last mile of
ML engineering**: how a model becomes a service people can use and trust.
That last mile is most of what production ML teams actually do.

---

## Concepts explained simply

**What is an API?**
An API is a waiter in a restaurant. The kitchen (your DuckDB file and ML
code) can cook, but customers can't walk into the kitchen. The waiter (API)
takes a structured order ("table 4 wants the backtest results"), goes to the
kitchen, and brings back the food in a standard format (JSON).

**What is an endpoint?**
One item on the menu. `GET /api/alerts` is "bring me the alert feed."
`GET /api/clusters/12` is "bring me details for cluster 12." Each endpoint
is one URL + one job.

**What is uvicorn?**
FastAPI defines *what* your API does. Uvicorn is the engine that actually
*runs* it — it listens on a network port (like 8000), accepts incoming
requests, and hands them to your FastAPI code. FastAPI is the recipe;
uvicorn is the stove.

**Path parameter vs query parameter?**
- Path parameter: part of the URL itself — `/api/clusters/12` (the `12`).
  Use it when the value identifies *which thing* you want.
- Query parameter: after a `?` — `/api/alerts?limit=20&component=BRAKES`.
  Use it for *options*: filters, limits, sorting.

**What is a response model?**
A contract that says exactly what shape your JSON answer has. In FastAPI you
write it as a Pydantic class. It is like a printed menu photo: the customer
knows exactly what arrives, and FastAPI rejects anything malformed.

**What is a container (Docker)?**
A container is a lunchbox that holds your app *plus everything it needs to
run*: Python 3, your libraries, your code. Your laptop and a cloud server
have different Python versions and missing libraries — the lunchbox doesn't
care. If it runs in the container on your Mac, it runs in the container
anywhere.

**What is observability?**
Knowing what your running app is doing without sitting next to it.
Two halves here:
- **Error tracking (Sentry):** when your app crashes for a user at 3 a.m.,
  you get the full error report with the exact line of code.
- **Metrics (Datadog):** numbers over time — how slow is the API, how much
  does each Claude report cost. A car dashboard, not the engine.

**Rule for this phase:** *monitoring is seasoning, not the meal.* Hard cap
of half a day total on Sentry + Datadog.

---

## Step-by-step walkthrough

> All commands assume macOS with `sh`, run from
> `quality-intelligence-pipeline/`, with your venv active:
>
> ```sh
> cd ~/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
> . .venv/bin/activate
> ```

### Day 1 — Hello, FastAPI

Install the tools:

```sh
pip install "fastapi[standard]" uvicorn
pip freeze > requirements.txt
```

Create the folders:

```sh
mkdir -p src/api/routes dashboard
touch src/api/__init__.py src/api/routes/__init__.py
```

Create `src/api/main.py`:

```python
# src/api/main.py
from fastapi import FastAPI                # the framework class

# Create the app object. uvicorn looks for this variable by name.
app = FastAPI(
    title="Quality Intelligence API",      # shows up in the auto docs
    version="1.0",
)

@app.get("/health")                        # register a GET endpoint at /health
def health():
    # FastAPI converts this dict to JSON automatically.
    return {"status": "ok"}
```

Run it:

```sh
uvicorn src.api.main:app --reload --port 8000
```

`src.api.main:app` means: file `src/api/main.py`, variable `app`.
`--reload` restarts the server every time you save a file (dev only).

**Expected output:**

```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

Open `http://127.0.0.1:8000/health` in your browser → `{"status":"ok"}`.
Open `http://127.0.0.1:8000/docs` → free interactive documentation. FastAPI
builds this page for every endpoint automatically. You will use it constantly.

**Troubleshooting**
- `ModuleNotFoundError: No module named 'src'` → you ran uvicorn from the
  wrong folder. `cd` to `quality-intelligence-pipeline/` first.
- `Address already in use` → something else is on port 8000. Use
  `--port 8001` or stop the other process.

### Day 2 — The four real endpoints

One shared DB helper. Create `src/api/db.py`:

```python
# src/api/db.py
import duckdb                              # our warehouse from Phase 1

DB_PATH = "data/nhtsa.duckdb"              # the file Phases 1-8 filled

def get_conn():
    # read_only=True: the API only reads. It can never corrupt your data,
    # and several requests can read at the same time safely.
    return duckdb.connect(DB_PATH, read_only=True)
```

Create `src/api/routes/alerts.py`:

```python
# src/api/routes/alerts.py
from fastapi import APIRouter, Query       # APIRouter = a mini-app we plug in
from pydantic import BaseModel             # for the response contract
from datetime import date
from src.api.db import get_conn

router = APIRouter()

class Alert(BaseModel):
    # The contract: every alert in the response has exactly these fields.
    component: str                          # e.g. "SERVICE BRAKES"
    vehicle: str                            # e.g. "CHEVROLET BOLT 2020"
    week: date                              # the week the spike happened
    complaint_count: int                    # complaints that week
    zscore: float                           # how abnormal (from Phase 3)

@router.get("/api/alerts", response_model=list[Alert])
def get_alerts(
    limit: int = Query(default=20, le=100),      # query param: ?limit=20
    component: str | None = Query(default=None), # optional filter
):
    """The emerging-issue feed: most abnormal recent spikes first."""
    sql = """
        SELECT component, vehicle, week, complaint_count, zscore
        FROM weekly_anomalies            -- table written by src/ml/anomaly.py
        WHERE is_anomaly = TRUE
    """
    params = []
    if component:                        # add the filter only if asked for
        sql += " AND component = ?"
        params.append(component)
    sql += " ORDER BY week DESC, zscore DESC LIMIT ?"
    params.append(limit)

    rows = get_conn().execute(sql, params).fetchall()
    # Turn each tuple row into a dict; FastAPI validates it against Alert.
    cols = ["component", "vehicle", "week", "complaint_count", "zscore"]
    return [dict(zip(cols, r)) for r in rows]
```

> **Adapt the table/column names** to whatever your Phase 3 code actually
> writes. Check with: `duckdb data/nhtsa.duckdb -c "SHOW TABLES;"`

Create `src/api/routes/clusters.py`:

```python
# src/api/routes/clusters.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.api.db import get_conn

router = APIRouter()

class ClusterDetail(BaseModel):
    cluster_id: int
    name: str                               # your hand-written Phase 5 name
    size: int                               # number of complaints in it
    top_terms: list[str]                    # most common words
    example_complaints: list[str]           # 3 real complaint texts

@router.get("/api/clusters/{cluster_id}", response_model=ClusterDetail)
def get_cluster(cluster_id: int):           # path param: /api/clusters/12
    """Detail view of one issue cluster from Phase 5."""
    conn = get_conn()
    row = conn.execute(
        "SELECT cluster_id, name, size, top_terms FROM clusters WHERE cluster_id = ?",
        [cluster_id],
    ).fetchone()
    if row is None:
        # 404 = "not found". Always answer clearly when an id doesn't exist.
        raise HTTPException(status_code=404, detail="Cluster not found")

    examples = conn.execute(
        "SELECT complaint_text FROM complaints WHERE cluster_id = ? LIMIT 3",
        [cluster_id],
    ).fetchall()

    return {
        "cluster_id": row[0],
        "name": row[1],
        "size": row[2],
        "top_terms": row[3].split(","),     # stored as comma-separated text
        "example_complaints": [e[0] for e in examples],
    }
```

Create `src/api/routes/reports.py`:

```python
# src/api/routes/reports.py
from fastapi import APIRouter, HTTPException
from src.api.db import get_conn

router = APIRouter()

@router.get("/api/reports/{cluster_id}")
def get_report(cluster_id: int):
    """The Claude RCA report for a cluster (generated in Phase 8).
    We serve the CACHED report from the DB — we never call Claude
    live inside a web request (slow + costs money on every click)."""
    row = get_conn().execute(
        "SELECT report_json FROM rca_reports WHERE cluster_id = ?",
        [cluster_id],
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="No report for this cluster")
    import json
    return json.loads(row[0])               # report stored as JSON text
```

Create `src/api/routes/backtest.py`:

```python
# src/api/routes/backtest.py
from fastapi import APIRouter
from src.api.db import get_conn

router = APIRouter()

@router.get("/api/backtest")
def get_backtest():
    """THE scoreboard: the Phase 7 lead-time table. This is the moat."""
    rows = get_conn().execute("""
        SELECT recall_id, component, alert_date, recall_date, lead_time_days
        FROM backtest_results            -- written by src/backtest/engine.py
        ORDER BY lead_time_days DESC
    """).fetchall()
    cols = ["recall_id", "component", "alert_date", "recall_date", "lead_time_days"]
    table = [dict(zip(cols, r)) for r in rows]
    caught = [r for r in table if r["lead_time_days"] is not None]
    leads = sorted(r["lead_time_days"] for r in caught)
    return {
        "rows": table,
        "recalls_caught": len(caught),
        "recalls_total": len(table),
        # median lead time: the headline number of the whole project
        "median_lead_days": leads[len(leads) // 2] if leads else None,
    }
```

Plug the routers into `src/api/main.py` (add below `app = FastAPI(...)`):

```python
from src.api.routes import alerts, clusters, reports, backtest

app.include_router(alerts.router)
app.include_router(clusters.router)
app.include_router(reports.router)
app.include_router(backtest.router)
```

Test every endpoint at `http://127.0.0.1:8000/docs` — click "Try it out".

**Troubleshooting**
- `Catalog Error: Table ... does not exist` → your table names differ. Run
  `SHOW TABLES;` and adjust the SQL. Do not guess.
- Pydantic validation error → a column type doesn't match your model
  (e.g. `week` is a string, not a date). Fix the model or cast in SQL.

### Day 3–4 — The dashboard (one page, lean)

**Recommendation: one HTML file + `fetch` + Plotly.js.** No React, no build
step, no 50 npm packages. You can go React later if you want; for a solo
demo, one file you fully understand beats a framework you don't.
(That is Rule #2 — baseline before fancy — applied to frontend.)

Create `dashboard/index.html`:

```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Quality Intelligence</title>
  <!-- Plotly from a CDN: charts with zero install -->
  <script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
  <style>
    body { font-family: -apple-system, sans-serif; margin: 0; background: #0f1115; color: #e6e6e6; }
    header { padding: 16px 24px; border-bottom: 1px solid #2a2d34; }
    nav button { margin-right: 8px; padding: 8px 14px; cursor: pointer;
                 background: #1c1f26; color: #e6e6e6; border: 1px solid #2a2d34; border-radius: 6px; }
    nav button.active { background: #2563eb; border-color: #2563eb; }
    section { display: none; padding: 24px; }
    section.visible { display: block; }
    table { border-collapse: collapse; width: 100%; }
    th, td { border-bottom: 1px solid #2a2d34; padding: 8px 12px; text-align: left; }
    .lead-pos { color: #4ade80; font-weight: bold; }   /* green = early warning */
    .miss { color: #f87171; }                          /* red = missed recall  */
  </style>
</head>
<body>
<header>
  <h2>AI Product Quality Intelligence</h2>
  <nav>
    <!-- Four buttons switch between the four views -->
    <button data-view="alerts" class="active">Alert Feed</button>
    <button data-view="backtest">Backtest Scoreboard</button>
    <button data-view="clusters">Cluster Explorer</button>
    <button data-view="report">AI Report</button>
  </nav>
</header>

<section id="alerts" class="visible"><h3>Emerging Issues</h3><div id="alerts-table"></div></section>
<section id="backtest"><h3>Backtest vs Real Recalls</h3><p id="headline"></p><div id="backtest-table"></div></section>
<section id="clusters"><h3>Cluster Explorer</h3>
  <input id="cluster-id" type="number" value="0"> <button id="load-cluster">Load</button>
  <div id="cluster-detail"></div></section>
<section id="report"><h3>AI Root-Cause Report</h3>
  <input id="report-id" type="number" value="0"> <button id="load-report">Load</button>
  <pre id="report-body" style="white-space: pre-wrap"></pre></section>

<script>
// Same origin as the API because FastAPI will serve this file (next step).
const API = "";

// --- view switching: show one section, hide the rest -----------------
document.querySelectorAll("nav button").forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll("nav button").forEach(b => b.classList.remove("active"));
    document.querySelectorAll("section").forEach(s => s.classList.remove("visible"));
    btn.classList.add("active");
    document.getElementById(btn.dataset.view).classList.add("visible");
  };
});

// --- tiny helper: array of objects -> HTML table ----------------------
function toTable(rows) {
  if (!rows.length) return "<p>No data.</p>";
  const cols = Object.keys(rows[0]);
  const head = cols.map(c => `<th>${c}</th>`).join("");
  const body = rows.map(r =>
    `<tr>${cols.map(c => `<td>${r[c] ?? "—"}</td>`).join("")}</tr>`).join("");
  return `<table><tr>${head}</tr>${body}</table>`;
}

// --- view 1: alert feed ------------------------------------------------
fetch(API + "/api/alerts?limit=20")
  .then(r => r.json())
  .then(rows => { document.getElementById("alerts-table").innerHTML = toTable(rows); });

// --- view 2: backtest scoreboard (THE moat) ----------------------------
fetch(API + "/api/backtest")
  .then(r => r.json())
  .then(d => {
    document.getElementById("headline").innerHTML =
      `<b>Caught ${d.recalls_caught} of ${d.recalls_total} recalls early.
       Median lead time: ${d.median_lead_days} days.</b>`;
    // color-code: green lead time, red misses
    const rows = d.rows.map(r => ({
      ...r,
      lead_time_days: r.lead_time_days === null
        ? `<span class="miss">missed</span>`
        : `<span class="lead-pos">+${r.lead_time_days}d</span>`,
    }));
    document.getElementById("backtest-table").innerHTML = toTable(rows);
  });

// --- view 3: cluster explorer ------------------------------------------
document.getElementById("load-cluster").onclick = async () => {
  const id = document.getElementById("cluster-id").value;
  const r = await fetch(API + "/api/clusters/" + id);
  if (!r.ok) { document.getElementById("cluster-detail").innerHTML = "<p>Not found.</p>"; return; }
  const c = await r.json();
  document.getElementById("cluster-detail").innerHTML = `
    <h4>${c.name} (${c.size} complaints)</h4>
    <p>Top terms: ${c.top_terms.join(", ")}</p>
    <ul>${c.example_complaints.map(t => `<li>${t}</li>`).join("")}</ul>`;
};

// --- view 4: AI report viewer -------------------------------------------
document.getElementById("load-report").onclick = async () => {
  const id = document.getElementById("report-id").value;
  const r = await fetch(API + "/api/reports/" + id);
  if (!r.ok) { document.getElementById("report-body").textContent = "No report."; return; }
  document.getElementById("report-body").textContent =
    JSON.stringify(await r.json(), null, 2);   // pretty-printed for now
};
</script>
</body>
</html>
```

Make FastAPI serve the dashboard. Add to `src/api/main.py`:

```python
from fastapi.staticfiles import StaticFiles

# Mount LAST so /api/* routes are matched first.
# html=True serves dashboard/index.html at "/".
app.mount("/", StaticFiles(directory="dashboard", html=True), name="dashboard")
```

Open `http://127.0.0.1:8000/` — your product exists. Spend the rest of Day 4
polishing **this one page**: real data in every view, sensible defaults,
maybe one Plotly time-series chart on the alerts view. One page that looks
great beats ten that look okay.

### Day 5 — Docker

Install Docker Desktop for Mac from docker.com, open it once, then verify:

```sh
docker --version
```

Create `Dockerfile` in the repo root:

```dockerfile
# Start from an official small Python image (the base layer of the lunchbox)
FROM python:3.12-slim

# Work inside /app in the container
WORKDIR /app

# Copy requirements first — Docker caches this layer, so rebuilding after a
# code change does not reinstall every library
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the code and assets the app needs
COPY src/ src/
COPY dashboard/ dashboard/
COPY data/nhtsa.duckdb data/nhtsa.duckdb

# Document that the app listens on port 8000
EXPOSE 8000

# The command run when the container starts (no --reload in production)
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Create / update `docker-compose.yml` in the repo root:

```yaml
services:
  api:
    build: .                 # build from the Dockerfile in this folder
    ports:
      - "8000:8000"          # laptop port 8000 -> container port 8000
    environment:
      - SENTRY_DSN=${SENTRY_DSN:-}   # passed from your shell, empty if unset
    restart: unless-stopped
```

Build and run:

```sh
docker compose up --build
```

**Expected output:** build steps scroll by, then the familiar
`Uvicorn running on http://0.0.0.0:8000`. Open `http://localhost:8000/`.

**Troubleshooting**
- `Cannot connect to the Docker daemon` → Docker Desktop app isn't running.
- DB file missing in the image → make sure `data/nhtsa.duckdb` exists before
  building, and that `.dockerignore` (if you add one) doesn't exclude it.
- Note: Python 3.12 in the container vs 3.14 locally is fine here — the
  container is its own world. If a library complains, match versions.

### Day 6 — Deploy

Pick **one** host. Good options:

| Host | Cost | Notes |
|---|---|---|
| **DigitalOcean** | Student Pack credits | App Platform deploys straight from a Dockerfile in your GitHub repo. Most "real job" experience. |
| **Azure** | Student Pack credits | App Service for Containers. More setup. |
| **Hugging Face Spaces** | Free | Docker Spaces; great for ML demos. |
| **Railway / Fly.io** | Free tier | Detects the Dockerfile, easy. |

Recommended path — **DigitalOcean App Platform** (uses your Student Pack):

1. Push your repo to GitHub (the DuckDB file must be in the repo or
   downloadable on start — if it is large, add a small startup script that
   re-runs ingestion, or use Git LFS).
2. DigitalOcean → Apps → Create App → connect the GitHub repo.
3. It detects the `Dockerfile`. Choose the smallest instance.
4. Set HTTP port to **8000**. Deploy.
5. You get a public `https://...ondigitalocean.app` URL. Open it on your
   phone to confirm it works from outside your laptop.

### Day 7 — Observability (HARD CAP: half a day)

**Sentry (about 30 minutes).** Create a free account via the Student Pack,
make a "FastAPI" project, copy your DSN (a URL that identifies your app).

```sh
pip install "sentry-sdk[fastapi]"
pip freeze > requirements.txt
```

Add to the **top** of `src/api/main.py`, before `app = FastAPI(...)`:

```python
import os
import sentry_sdk

# Only enable if the DSN is set — local dev stays quiet.
if os.environ.get("SENTRY_DSN"):
    sentry_sdk.init(
        dsn=os.environ["SENTRY_DSN"],     # never hardcode secrets in code
        traces_sample_rate=0.2,           # trace 20% of requests (free-tier friendly)
    )
```

Set `SENTRY_DSN` as an environment variable on your host (DigitalOcean:
App → Settings → Environment Variables). Then **prove it works** — add a
temporary endpoint, deploy, hit it once, and delete it after:

```python
@app.get("/api/boom")
def boom():
    raise ValueError("Test error for Sentry")   # appears in Sentry in seconds
```

**Datadog (the rest of the half-day).** Activate via Student Pack. Ship
**only these 3–4 metrics** — nothing more:

1. `api.request.latency_ms` — how slow each request is
2. `pipeline.run.duration_s` — how long an ingestion/ML run takes
3. `claude.cost_per_report_usd` — from your Phase 8 cost ledger
4. `claude.cache_hit_rate` — from your Phase 8 cache

The simplest path (no Datadog agent needed) is the HTTP API:

```python
# src/api/metrics.py
import os, time, requests

DD_KEY = os.environ.get("DD_API_KEY")     # set on the host, like Sentry

def send_metric(name: str, value: float):
    """Fire one number at Datadog. Fail silently — monitoring must
    never break the product it monitors."""
    if not DD_KEY:
        return
    try:
        requests.post(
            "https://api.datadoghq.com/api/v2/series",
            headers={"DD-API-KEY": DD_KEY},
            json={"series": [{
                "metric": name,
                "type": 3,                                 # 3 = gauge
                "points": [{"timestamp": int(time.time()), "value": value}],
            }]},
            timeout=2,
        )
    except Exception:
        pass
```

Measure API latency with one middleware in `src/api/main.py`:

```python
import time
from src.api.metrics import send_metric

@app.middleware("http")
async def track_latency(request, call_next):
    start = time.perf_counter()             # high-precision clock
    response = await call_next(request)     # run the actual endpoint
    ms = (time.perf_counter() - start) * 1000
    send_metric("api.request.latency_ms", ms)
    return response
```

In Datadog, create **one small dashboard** with those 3–4 metrics. Click
around your live site to generate traffic. Done. Stop. Walk away.

---

## Self-test checkpoint

Answer without looking, then check the answers at the bottom.

1. What is the difference between FastAPI and uvicorn?
2. In `/api/clusters/12?verbose=true`, which part is the path parameter and
   which is the query parameter?
3. Why does the reports endpoint serve a cached report instead of calling
   Claude live inside the request?
4. Why does the Dockerfile copy `requirements.txt` and run `pip install`
   *before* copying the source code?
5. What problem does a container solve that "just send them my code"
   does not?
6. What is the difference between what Sentry gives you and what Datadog
   gives you?
7. Why does `send_metric` swallow all exceptions?
8. Why mount the static dashboard *after* including the API routers?

---

## Common beginner mistakes

1. **Building ten dashboard pages.** One polished page is the goal. Every
   extra page steals polish from the one that matters.
2. **Calling Claude inside a web request.** Slow, expensive, and a stranger
   clicking your demo spends your money. Generate reports offline, serve
   from cache.
3. **Hardcoding secrets.** A Sentry DSN or Datadog key committed to GitHub
   is public forever. Always `os.environ`, always set on the host.
4. **Opening the DB read-write in the API.** Use `read_only=True`. The API
   reads; pipelines write.
5. **Letting monitoring eat the week.** Datadog has 1,000 shiny features.
   You need 4 metrics and one dashboard. Half a day, hard cap.
6. **Never testing from outside.** "Works on localhost" is not deployed.
   Open the live URL on your phone, on mobile data.

---

## Definition of done

- [ ] `uvicorn src.api.main:app` serves all 4 endpoints with real data
- [ ] `/docs` shows and exercises every endpoint
- [ ] `dashboard/index.html` shows all four views with real data
- [ ] `docker compose up` works from a fresh clone of the repo
- [ ] A live public URL anyone can open (test on your phone)
- [ ] A deliberate test error appears in Sentry
- [ ] Datadog dashboard shows real traffic on your 3–4 metrics
- [ ] You can explain every line of `main.py` and the `Dockerfile`

---

## Interview checkpoint

**Q: "Is it deployed? How do you monitor it?"**

> "Yes — here's the live URL. It's a FastAPI app in a Docker container on
> DigitalOcean. For monitoring I kept it deliberately lean: Sentry catches
> any unhandled exception with the full stack trace, and I ship four custom
> metrics to Datadog — API latency, pipeline run duration, Claude cost per
> RCA report, and cache hit rate. Those four cover the questions I actually
> care about: is it fast, is it healthy, and what does the AI layer cost."

**Q: "Why didn't you use React / Kubernetes / a bigger stack?"**

> "Scale didn't justify it. One HTML page with fetch and Plotly serves a
> single-user demo perfectly, and I can explain every line. Same logic as
> my ML choices: baseline first, complexity only when the simple thing
> fails."

---

## Self-test answers

1. FastAPI defines the endpoints and logic; uvicorn is the server that runs
   the app and handles network connections.
2. `12` is the path parameter (identifies which cluster); `verbose=true` is
   the query parameter (an option).
3. Live calls are slow and cost money per click; cached reports are instant,
   free to serve, and already verified.
4. Docker caches layers. Dependencies change rarely, code changes often —
   this order means code edits don't trigger a full reinstall.
5. The container bundles the exact Python version and all libraries, so it
   runs identically on any machine — no "works on my machine."
6. Sentry: error reports with stack traces when something breaks. Datadog:
   numeric metrics over time (latency, cost) for trends and health.
7. Monitoring must never crash the product. If Datadog is down or the key
   is missing, the API should still serve users normally.
8. Route matching order: if `/` is mounted first it could swallow `/api/*`
   requests before the routers see them.

---

## What's next

Phase 10 (`phase10_launch.md`): turn this live, monitored product into a
career weapon — results-first README, the case study post, a 3-minute demo
video, and direct outreach to the people who should hire you.
