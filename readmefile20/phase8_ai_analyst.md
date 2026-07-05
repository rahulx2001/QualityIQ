# Phase 8 — The AI Analyst: A Grounded, Cited, Cached Claude Layer

**Part of Master Plan v2 — Phase 8 (Weeks 16–17)**

---

## What you will achieve

- Use your own Claude API key with the official `anthropic` Python SDK.
- Build an **AI analyst**: input = a complaint cluster + its anomaly timeline; output = a structured root-cause-analysis (RCA) report.
- Enforce **grounding** — the anti-hallucination contract: Claude may only cite complaint IDs (ODI numbers) it was actually shown, and you *verify* every citation in code.
- Get **structured JSON output** (symptoms, suspected root cause, affected population, severity, evidence) instead of free-flowing prose.
- Build **two-tier caching**: a local DuckDB response cache + Anthropic prompt caching.
- Track **cost per report** with a small cost ledger table.
- Handle the API key safely: `.env` file, `python-dotenv`, never hardcoded, never committed.

You will ship `src/ai/analyst.py`, `src/ai/cache.py`, and `src/ai/cost_ledger.py`.

---

## Why this matters

Your ML pipeline finds the piles (clusters) and the spikes (anomalies). But a quality engineer at a manufacturer does not want a cluster ID — they want a readable investigation brief: *what is failing, why we think so, who is affected, how severe, and the evidence.* That last word is the whole game.

Most "LLM projects" are a thin wrapper around a chat call, and interviewers know it. Yours is different in three ways that map directly to interview questions:

- **Grounding + verified citations** → answers "How do you stop the LLM from hallucinating?" with an engineering design, not a hope.
- **Two-tier caching** → answers "How do you control LLM costs in production?" with measured numbers.
- **Cost ledger** → answers "What does a report cost?" with "$0.0X per report, and caching saved Y%" — a sentence that sounds like someone who has run LLMs in production.

This is also exactly the Axion-style product surface: ML detects, the LLM explains, and every claim traces back to a real customer complaint.

---

## Concepts explained simply

### The Claude API in one paragraph

You send a list of messages (your prompt) over the internet to Anthropic's servers; a Claude model reads them and sends text back. You pay per **token** (a token ≈ ¾ of an English word) — both for tokens you send (input) and tokens Claude writes (output). The Python SDK wraps this in one call: `client.messages.create(...)`. Key parameters:

- `model` — which Claude to use. We use `"claude-sonnet-4-5"` in examples. **Check the Anthropic docs for current model names and prices** — they change, and hardcoded prices in tutorials (including this one) go stale.
- `max_tokens` — a hard ceiling on how much Claude may write. A cost seatbelt.
- `system` — the standing instructions ("you are a quality analyst, here are your rules"). The user message then carries the per-request data.

### Grounding — the anti-hallucination contract

LLMs are confident writers, not databases. Ask an ungrounded model about brake failures and it may invent a plausible-sounding complaint that does not exist. Our contract has three layers, like a courtroom:

1. **Only the evidence on the table.** The prompt contains real complaints with their ODI numbers. The system prompt says: *use ONLY these; cite ODI numbers for every claim; if the evidence does not support a conclusion, say so.*
2. **Citations required.** The output JSON must list the ODI numbers supporting each finding.
3. **The judge checks.** Your code verifies every cited ODI number against the set you actually sent. An invented citation = the report is rejected. No trust, only verification.

The result: every claim in a report can be clicked through to a real complaint in your database.

### Structured output

Free prose is nice for humans, useless for a product (you cannot render it in a dashboard or store it in a table). So we ask Claude to answer **only** in JSON with fixed keys: `symptoms`, `suspected_root_cause`, `affected_population`, `severity_assessment`, `evidence` (with `odi_numbers`). Then we `json.loads` it and validate. Think of it as giving Claude a form to fill in instead of a blank page.

### Two-tier caching

- **Tier 1 — local cache (yours).** Before calling the API, hash the full prompt (SHA-256). If you have seen this exact hash before, return the saved response from DuckDB. Cost: $0. Re-running your pipeline becomes free and instant.
- **Tier 2 — Anthropic prompt caching (theirs).** Your system prompt (rules + report format) is identical across every report. Mark it with `cache_control: {"type": "ephemeral"}` and Anthropic stores it on their side for a few minutes; subsequent calls re-read it at a fraction of the input price. Tier 1 avoids repeat calls entirely; Tier 2 makes the unavoidable calls cheaper.

Analogy: Tier 1 is keeping a photocopy of an answer you already received. Tier 2 is the teacher remembering your standing instructions so you do not have to repeat them every time you ask a new question.

### Tokens and cost tracking

Every API response includes a `usage` object: how many input tokens you sent, how many output tokens Claude wrote, and how many input tokens were written-to/read-from the prompt cache. Multiply by per-token prices and you get the cost of that exact call. We log every call to a `cost_ledger` table so "what does a report cost?" is a SQL query, not a guess.

### API key security

Your API key is a password attached to your credit card. Three rules: it lives in a `.env` file; `.env` is listed in `.gitignore` so it can never be committed; code reads it via `python-dotenv` + environment variables. A key pushed to GitHub gets found by scanner bots within minutes — this is not theoretical.

---

## Step-by-step walkthrough

All commands assume macOS `sh`, from the project root.

### Day 1 — Secure setup and your first API call

```sh
cd /Users/rahulkumarsinghj/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
. .venv/bin/activate
pip install anthropic python-dotenv
mkdir -p src/ai
touch src/ai/__init__.py
```

Create the `.env` file (paste your real key in place of the placeholder):

```sh
echo 'ANTHROPIC_API_KEY=sk-ant-your-key-here' > .env
```

Now make sure git can never see it, and verify:

```sh
echo '.env' >> .gitignore
git check-ignore .env && echo "SAFE: .env is ignored"
```

If that prints `SAFE: .env is ignored`, continue. If not, fix `.gitignore` before doing anything else.

Smoke-test the API:

```sh
python -c "
from dotenv import load_dotenv
load_dotenv()                          # loads ANTHROPIC_API_KEY from .env
from anthropic import Anthropic
client = Anthropic()                   # SDK reads the key from the environment
resp = client.messages.create(
    model='claude-sonnet-4-5',
    max_tokens=100,
    messages=[{'role': 'user', 'content': 'Say hello in five words.'}],
)
print(resp.content[0].text)
print('input tokens:', resp.usage.input_tokens,
      '| output tokens:', resp.usage.output_tokens)
"
```

**Expected output:**

```
Hello there, nice meeting you!
input tokens: 14 | output tokens: 9
```

**Troubleshooting:**
- `authentication_error` → key is wrong or `.env` was not loaded. Check for spaces around `=` in `.env`.
- `not_found_error` on the model → model names change over time; check the current list in the Anthropic docs and update the string.
- `ModuleNotFoundError: anthropic` → your venv is not active (`. .venv/bin/activate`).

### Day 2 — The local cache (Tier 1)

Create `src/ai/cache.py`:

```python
"""Tier-1 cache: store Claude responses locally in DuckDB.

Same prompt -> same stored answer, zero API cost. This makes pipeline
re-runs free and the whole system reproducible offline.
"""

import duckdb                          # local storage
import hashlib                         # to fingerprint prompts
import json                            # responses stored as JSON text
from datetime import datetime, timezone   # timestamps for the cache rows

DB_PATH = "data/nhtsa.duckdb"          # reuse the project warehouse


def _connect():
    """Open the DB and make sure the cache table exists."""
    con = duckdb.connect(DB_PATH)      # read-write this time
    con.sql("""
        CREATE TABLE IF NOT EXISTS ai_cache (
            prompt_hash TEXT PRIMARY KEY,   -- SHA-256 fingerprint of the prompt
            response    TEXT,               -- the raw response JSON
            created_at  TIMESTAMP           -- when it was cached
        )
    """)
    return con


def prompt_hash(system: str, user: str, model: str) -> str:
    """Fingerprint the FULL request. If any part changes, the hash changes,
    so we never serve a stale answer for a different question."""
    blob = json.dumps({"system": system, "user": user, "model": model})
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def get(h: str):
    """Return the cached response text, or None if we never saw this prompt."""
    con = _connect()
    row = con.sql(
        "SELECT response FROM ai_cache WHERE prompt_hash = ?", params=[h]
    ).fetchone()
    con.close()
    return row[0] if row else None     # row is a 1-tuple or None


def put(h: str, response_text: str):
    """Store a fresh response under its prompt hash."""
    con = _connect()
    con.sql(
        "INSERT OR REPLACE INTO ai_cache VALUES (?, ?, ?)",
        params=[h, response_text, datetime.now(timezone.utc)],
    )
    con.close()
```

### Day 3 — The cost ledger

Create `src/ai/cost_ledger.py`:

```python
"""Track the cost of every Claude call in a DuckDB table.

'What does a report cost?' should be a SQL query, not a guess.
"""

import duckdb
from datetime import datetime, timezone

DB_PATH = "data/nhtsa.duckdb"

# Prices in USD per MILLION tokens. THESE GO STALE — check the current
# pricing page at docs.anthropic.com and update before trusting any total.
PRICE_PER_MTOK = {
    "input": 3.00,          # normal input tokens
    "output": 15.00,        # output tokens
    "cache_write": 3.75,    # writing the system prompt into Anthropic's cache
    "cache_read": 0.30,     # re-reading it on later calls (the big saving)
}


def _connect():
    """Open the DB and ensure the ledger table exists."""
    con = duckdb.connect(DB_PATH)
    con.sql("""
        CREATE TABLE IF NOT EXISTS cost_ledger (
            ts             TIMESTAMP,   -- when the call happened
            report_id      TEXT,        -- which report this call produced
            model          TEXT,        -- model used
            input_tokens   BIGINT,      -- normal input tokens
            output_tokens  BIGINT,      -- tokens Claude wrote
            cache_write    BIGINT,      -- tokens written to Anthropic's cache
            cache_read     BIGINT,      -- tokens served from Anthropic's cache
            cost_usd       DOUBLE,      -- computed cost of this call
            from_local_cache BOOLEAN    -- True = Tier-1 hit, cost 0
        )
    """)
    return con


def log_call(report_id: str, model: str, usage=None, local_hit: bool = False):
    """Record one call. Pass usage=None for local-cache hits (cost $0)."""
    if local_hit or usage is None:                 # Tier-1 hit: free
        inp = out = cw = cr = 0
        cost = 0.0
    else:                                          # real API call: read usage
        inp = usage.input_tokens                   # normal input tokens
        out = usage.output_tokens                  # output tokens
        # Cache fields may be absent on some responses; default to 0.
        cw = getattr(usage, "cache_creation_input_tokens", 0) or 0
        cr = getattr(usage, "cache_read_input_tokens", 0) or 0
        cost = (inp * PRICE_PER_MTOK["input"]      # convert each bucket
                + out * PRICE_PER_MTOK["output"]   #   to dollars at its
                + cw * PRICE_PER_MTOK["cache_write"]  # own rate, per
                + cr * PRICE_PER_MTOK["cache_read"]   # million tokens
                ) / 1_000_000
    con = _connect()
    con.sql("INSERT INTO cost_ledger VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            params=[datetime.now(timezone.utc), report_id, model,
                    inp, out, cw, cr, cost, local_hit])
    con.close()
    return cost


def summary():
    """Print the headline numbers for your case study."""
    con = duckdb.connect(DB_PATH, read_only=True)
    print(con.sql("""
        SELECT count(*)                          AS calls,
               sum(cost_usd)                     AS total_usd,
               avg(cost_usd)                     AS avg_usd_per_call,
               sum(from_local_cache::INT)        AS local_cache_hits
        FROM cost_ledger
    """))
    con.close()
```

### Day 4 — The analyst: grounding, structured output, citation verification

Create `src/ai/analyst.py`:

```python
"""Phase 8: the AI analyst.

Input: a cluster of complaints + its anomaly timeline.
Output: a structured RCA report where EVERY claim cites real ODI numbers,
verified in code against the complaints actually shown to the model.

Run with:  python -m src.ai.analyst <cluster_id>
"""

import json                              # parse Claude's JSON answer
import sys                               # read cluster id from the command line
import duckdb                            # load the evidence
from dotenv import load_dotenv           # load the API key from .env
from anthropic import Anthropic          # the Claude SDK

from src.ai import cache                 # Tier-1 local cache
from src.ai import cost_ledger           # the cost tracker

load_dotenv()                            # must happen before Anthropic()
DB_PATH = "data/nhtsa.duckdb"
MODEL = "claude-sonnet-4-5"              # check Anthropic docs for current names
MAX_EVIDENCE = 25                        # complaints per report (token budget)

# The standing rules. IDENTICAL for every report — which is exactly what
# makes Anthropic prompt caching (Tier 2) effective on it.
SYSTEM_PROMPT = """You are a senior automotive quality analyst.

You will receive numbered customer complaints, each with an ODI number,
plus a weekly anomaly timeline. Write a root-cause-analysis report.

HARD RULES:
1. Use ONLY the complaints provided. No outside knowledge about recalls,
   brands, or known defects.
2. Every claim must cite the ODI numbers of supporting complaints.
3. If the evidence is insufficient for a conclusion, say so explicitly.
4. Respond with ONLY a JSON object, no markdown fences, no extra text:
{
  "symptoms": [{"description": "...", "odi_numbers": ["..."]}],
  "suspected_root_cause": {"hypothesis": "...", "confidence": "low|medium|high",
                           "odi_numbers": ["..."]},
  "affected_population": {"description": "...", "odi_numbers": ["..."]},
  "severity_assessment": {"level": "low|medium|high|critical",
                          "reasoning": "...", "odi_numbers": ["..."]},
  "evidence": {"odi_numbers": ["every ODI number you relied on"]}
}"""


def load_cluster_evidence(cluster_id: int):
    """Load the complaints for one cluster, plus a weekly volume timeline.

    Assumes Phase 5 stored assignments in a 'cluster_assignments' table
    (odi_number, cluster_id). Adjust the JOIN if your table differs.
    """
    con = duckdb.connect(DB_PATH, read_only=True)
    complaints = con.sql("""
        SELECT c.odi_number, c.make, c.model, c.model_year,
               c.component, c.date_received, c.summary
        FROM complaints c
        JOIN cluster_assignments a ON c.odi_number = a.odi_number
        WHERE a.cluster_id = ?
        ORDER BY c.date_received DESC          -- most recent evidence first
        LIMIT ?                                 -- stay inside the token budget
    """, params=[cluster_id, MAX_EVIDENCE]).df()
    timeline = con.sql("""
        SELECT date_trunc('week', c.date_received) AS week, count(*) AS n
        FROM complaints c
        JOIN cluster_assignments a ON c.odi_number = a.odi_number
        WHERE a.cluster_id = ?
        GROUP BY 1 ORDER BY 1
    """, params=[cluster_id]).df()
    con.close()
    return complaints, timeline


def build_user_prompt(complaints, timeline) -> str:
    """Assemble the evidence into one user message. This text defines the
    ENTIRE world the model may cite from."""
    parts = ["## Weekly complaint volume (anomaly timeline)"]
    for _, r in timeline.iterrows():               # the spike context
        parts.append(f"{r['week']}: {r['n']} complaints")
    parts.append("\n## Complaints (the ONLY citable evidence)")
    for i, (_, c) in enumerate(complaints.iterrows(), 1):
        parts.append(
            f"[{i}] ODI {c['odi_number']} | {c['make']} {c['model']} "
            f"{c['model_year']} | {c['component']} | {c['date_received']}\n"
            f"{str(c['summary'])[:600]}"           # cap length per complaint
        )
    return "\n".join(parts)


def call_claude(system: str, user: str, report_id: str) -> str:
    """Two-tier cached Claude call. Returns the raw response text."""
    h = cache.prompt_hash(system, user, MODEL)     # fingerprint the request
    hit = cache.get(h)                             # Tier 1: seen it before?
    if hit is not None:
        cost_ledger.log_call(report_id, MODEL, usage=None, local_hit=True)
        print("Tier-1 cache hit — $0.00")
        return hit

    client = Anthropic()                           # key comes from the env
    resp = client.messages.create(
        model=MODEL,
        max_tokens=2000,                           # output ceiling = cost seatbelt
        system=[{                                  # Tier 2: Anthropic prompt cache
            "type": "text",
            "text": system,
            "cache_control": {"type": "ephemeral"},  # cache the constant rules
        }],
        messages=[{"role": "user", "content": user}],
    )
    text = resp.content[0].text                    # Claude's answer text
    cost = cost_ledger.log_call(report_id, MODEL, usage=resp.usage)
    print(f"API call cost: ${cost:.4f}")
    cache.put(h, text)                             # save for next time (Tier 1)
    return text


def verify_citations(report: dict, shown_odis: set) -> list:
    """THE GROUNDING CHECK: every cited ODI must be one we actually sent.

    Returns the list of invented citations (empty list = report is clean).
    """
    cited = set()                                       # collect every citation
    for s in report.get("symptoms", []):
        cited.update(s.get("odi_numbers", []))
    for key in ("suspected_root_cause", "affected_population",
                "severity_assessment", "evidence"):
        cited.update(report.get(key, {}).get("odi_numbers", []))
    return sorted(str(c) for c in cited if str(c) not in shown_odis)


def generate_report(cluster_id: int) -> dict:
    """End to end: load evidence -> ask Claude -> verify -> return report."""
    complaints, timeline = load_cluster_evidence(cluster_id)
    if complaints.empty:
        raise ValueError(f"No complaints found for cluster {cluster_id}")
    user_prompt = build_user_prompt(complaints, timeline)
    raw = call_claude(SYSTEM_PROMPT, user_prompt, f"cluster_{cluster_id}")

    report = json.loads(raw)                            # parse the JSON form
    shown = set(complaints["odi_number"].astype(str))   # the evidence we sent
    invented = verify_citations(report, shown)          # the judge checks
    if invented:                                        # hallucinated citations:
        raise ValueError(f"REJECTED — invented citations: {invented}")
    report["_meta"] = {"cluster_id": cluster_id,        # provenance for the UI
                       "complaints_shown": len(complaints)}
    return report


if __name__ == "__main__":
    cid = int(sys.argv[1]) if len(sys.argv) > 1 else 0   # default cluster 0
    rep = generate_report(cid)                           # the full pipeline
    print(json.dumps(rep, indent=2))                     # pretty-print result
    cost_ledger.summary()                                # the money headline
```

Run it twice to see both cache tiers in action:

```sh
python -m src.ai.analyst 0
python -m src.ai.analyst 0
```

**Expected output (first run, abbreviated):**

```
API call cost: $0.0312
{
  "symptoms": [
    {"description": "Loss of braking assistance at low speed",
     "odi_numbers": ["11412345", "11412890"]}
  ],
  "suspected_root_cause": {"hypothesis": "...", "confidence": "medium", ...},
  ...
}
┌───────┬───────────┬──────────────────┬──────────────────┐
│ calls │ total_usd │ avg_usd_per_call │ local_cache_hits │
│     1 │    0.0312 │           0.0312 │                0 │
└───────┴───────────┴──────────────────┴──────────────────┘
```

**Second run:** `Tier-1 cache hit — $0.00` and the ledger shows 2 calls, 1 local hit, same total. That ledger line — *"each report costs ~$0.03; re-runs are free"* — is your case-study sentence.

**Troubleshooting:**
- `json.JSONDecodeError` → Claude wrapped the JSON in ``` fences. Either strip fences before parsing (`raw.strip().removeprefix("```json").removesuffix("```")`) or strengthen rule 4 in the system prompt. This is the most common issue.
- `REJECTED — invented citations` → good news: your safety net works. Retry the call (delete the cache row first), and consider tightening the system prompt. Log how often this happens — that rejection rate is itself an interview-worthy measurement.
- `cluster_assignments does not exist` → check what Phase 5 named its output table (`DESCRIBE` / `SHOW TABLES`) and fix the JOIN.
- Cache write tokens but no cache reads → Anthropic's prompt cache expires after a few minutes of inactivity; calls must be close together to benefit. Generate reports in a batch loop to see real cache-read savings.

### Day 5 — Batch run, measure savings, write it up

Generate reports for your top clusters in one batch (so Tier-2 caching pays off), then read the ledger:

```sh
python -c "
from src.ai.analyst import generate_report
import json
for cid in [0, 1, 2, 3, 4]:                      # your 5 biggest clusters
    try:
        rep = generate_report(cid)
        with open(f'reports/rca_cluster_{cid}.json', 'w') as f:
            json.dump(rep, f, indent=2)
        print(f'cluster {cid}: OK')
    except Exception as e:
        print(f'cluster {cid}: {e}')
"
python -c "from src.ai.cost_ledger import summary; summary()"
```

Then compute the Tier-2 saving for your write-up: compare `cache_read` tokens (billed at the cheap rate) against what they would have cost at the normal input rate. Finally, click-test the grounding: pick any ODI number from a report and look it up —

```sh
python -c "
import duckdb
con = duckdb.connect('data/nhtsa.duckdb', read_only=True)
print(con.sql(\"SELECT odi_number, summary FROM complaints WHERE odi_number = '11412345'\"))
"
```

If every citation in every report resolves to a real complaint, you have met the phase's definition of done.

---

## Self-test checkpoint

1. Why must the API key live in `.env` instead of in the Python file?
2. What is grounding, and what are the three layers of our contract?
3. Why do we ask for JSON instead of a normal prose answer?
4. What is the difference between the Tier-1 (local) and Tier-2 (Anthropic) caches?
5. Why does the prompt hash include the system prompt and the model name, not just the user message?
6. Where do the token counts for the cost ledger come from?
7. What does `max_tokens` protect you from?
8. The model cites ODI 99999999, which you never sent. What does your code do, and why is that the right behavior?

*Answers at the end of this file.*

## Common beginner mistakes

1. **Hardcoding the API key.** `client = Anthropic(api_key="sk-ant-...")` in a file that gets committed. Scanner bots find leaked keys on GitHub within minutes and your account pays for it. `.env` + `.gitignore` + `python-dotenv`, always — and verify with `git check-ignore .env`.
2. **Trusting un-cited LLM claims.** A fluent, confident report with no verified citations is a liability, not a product. If a claim has no ODI numbers behind it — or cites numbers you never sent — it does not ship. Verification in code, not vibes.
3. **Parsing JSON with no failure plan.** Models sometimes add markdown fences or a friendly preamble. Wrap `json.loads` in error handling, strip fences, and retry once before giving up.
4. **No `max_tokens` discipline and no batch thinking.** Unbounded outputs and scattered one-off calls quietly burn money. Set the ceiling, batch your report generation so prompt caching actually hits.
5. **Caching on the user message only.** If the hash ignores the system prompt or model, improving your prompt later silently serves you stale answers from the old prompt. Hash the whole request.
6. **Trusting hardcoded prices.** Token prices and model names change. Treat the `PRICE_PER_MTOK` table as a config you re-check against the Anthropic docs, not as truth.

## Definition of done

- [ ] `src/ai/analyst.py`, `src/ai/cache.py`, `src/ai/cost_ledger.py` all exist and run.
- [ ] `.env` holds the key; `git check-ignore .env` confirms it can never be committed.
- [ ] Reports are structured JSON with the five required keys.
- [ ] `verify_citations` rejects any report citing an ODI number that was not shown.
- [ ] **Every claim in a generated report can be clicked through to a real complaint.**
- [ ] Running the same report twice hits the local cache ($0.00 on the second run).
- [ ] The system prompt uses `cache_control: ephemeral`, and you saw `cache_read` tokens in a batch run.
- [ ] The cost ledger answers: cost per report, total spend, and % saved by caching.

## Interview checkpoint

**Q: "How do you stop the LLM from hallucinating?"**
A: *"I don't fully stop it — I make hallucinations detectable and non-shippable. Three layers: first, the prompt contains only real complaints with their ODI numbers, and the system prompt forbids outside knowledge and requires citations for every claim. Second, the output is structured JSON where each finding lists its supporting ODI numbers. Third — the key part — my code verifies every cited ODI against the exact set sent in the prompt; an invented citation gets the whole report rejected. So every claim in a shipped report clicks through to a real complaint in the database. Trust comes from verification, not from the model."*

**Q: "How do you control LLM costs?"**
A: *"Two-tier caching plus a ledger. Locally I hash each full prompt and store responses in DuckDB, so re-runs cost zero. On Anthropic's side I mark the constant system prompt with ephemeral cache_control, so repeated calls re-read it at a fraction of the input rate. Every call logs its token counts and computed cost to a cost_ledger table — so I can tell you a report costs about three cents and what percentage caching saved, from data, not from memory."*

**Q: "Why structured output instead of letting the model write freely?"**
A: *"The report feeds a product — a dashboard and an API — so it needs fixed fields I can parse, validate, and store. JSON with a fixed schema also makes the grounding check mechanical: I know exactly where the citations live, so I can verify all of them in code."*

## What's next

Phase 9 — turn it into a product: FastAPI endpoints, one polished dashboard page (alert feed, backtest scoreboard, cluster explorer, RCA viewer), and deployment.

---

## Self-test answers

1. The key is a credential tied to your billing. Hardcoded keys get committed sooner or later, and leaked keys on public repos are harvested by bots within minutes. `.env` (ignored by git) + `python-dotenv` keeps the secret out of the codebase entirely.
2. Grounding means the model may only make claims supported by evidence it was actually shown. Our three layers: (1) the prompt contains only real complaints and rules forbidding outside knowledge, (2) the JSON schema requires ODI citations for every finding, (3) code verifies every cited ODI against the sent set and rejects reports with invented citations.
3. Because the output feeds software, not just a human reader: fixed keys can be parsed, validated, stored in DuckDB, and rendered in a dashboard — and the citation check needs to know exactly where citations live.
4. Tier 1 is your own DuckDB store keyed by a hash of the full prompt — an exact repeat costs $0 and never touches the network. Tier 2 is Anthropic's server-side prompt cache: real calls still happen, but the repeated system prompt is re-read at a much cheaper rate.
5. Because the response depends on all three. If you change the system prompt or switch models, the old cached answers are answers to a *different* question — hashing the full request guarantees you never serve them by mistake.
6. From the API response itself: `response.usage.input_tokens`, `output_tokens`, and the cache fields (`cache_creation_input_tokens`, `cache_read_input_tokens`). No estimation needed — the bill's own numbers.
7. Runaway output cost (and runaway latency). It is a hard ceiling on how many tokens Claude may write, so one bad prompt cannot produce a 50,000-token essay at output prices.
8. `verify_citations` returns it as an invented citation and `generate_report` raises an error — the report is rejected, not shipped. Right behavior because a report with even one fabricated citation cannot be trusted anywhere; failing loudly protects the product's core promise that every claim is clickable to real evidence.
