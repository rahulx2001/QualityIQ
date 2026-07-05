# Phase 1 — Get Real Data: NHTSA Ingestion into DuckDB

**Part of Master Plan v2 — Phase 1 (Weeks 3–4)**

---

## What you will achieve

- Pick **5 real vehicles** with famous 2018–2023 recalls (your backtest "answer key").
- Download NHTSA's **bulk flat files** — every vehicle complaint and every recall — and load them into DuckDB. This is the **primary** ingestion path.
- Write a small **API connector** with `requests` as the **secondary** path, used later for refreshing recent data and validating the bulk load.
- Understand JSON, APIs, pagination, retries, and **idempotent** scripts.
- **Read 100 raw complaints with your own eyes** (mandatory — no skipping).
- One command rebuilds the whole database from scratch.

## Why this matters

The business story is: *"This system reads real complaints and flags defects before official recalls."* That requires two datasets: the **complaints** (the noisy signal) and the **recalls** (the ground-truth answer key with dates). Phase 7's backtest — the moat of the whole project — replays history, so it needs **years of historical complaints**. The API serves recent slices nicely, but for full history the bulk flat files are the right tool. That's why flat files are primary and the API is the refresh connector.

Interview value: "How did you collect your data? What broke?" is a standard ML interview question. After this phase you'll have real war stories: a 1–2 GB tab-separated file with broken rows, duplicate records, date parsing surprises. Real answers beat textbook answers.

## Concepts explained simply

- **API (Application Programming Interface)**: a website made for programs instead of humans. You send a URL with parameters; it answers with data instead of a web page.
- **JSON**: the text format APIs answer in. It looks exactly like Python dicts and lists: `{"count": 2, "results": [{...}, {...}]}`. Curly braces = dict, square brackets = list.
- **HTTP status code**: the API's reply mood. `200` = OK. `404` = not found. `429` = "you're asking too fast, slow down". `500` = the server itself broke.
- **Rate limit**: the maximum requests per minute an API allows. Go over it → `429`. The fix is to pause between requests.
- **Retry with backoff**: if a request fails, wait a bit and try again — waiting longer each time. Like knocking on a door: knock, wait 2s, knock, wait 4s...
- **Pagination**: big results come in pages, like a book. You ask for page 1, then page 2, until empty.
- **Bulk flat file**: instead of asking the API a thousand times, you download one big file containing everything. NHTSA publishes these as zipped, **tab-separated** files (like CSV, but columns are split by a TAB character instead of a comma).
- **Idempotent script**: a script you can run twice and get the same end state — no duplicated rows, no broken half-loads. Like a thermostat: "set to 20°C" twice still gives 20°C. We achieve this by dropping and rebuilding tables each run.
- **Facts vs dimensions** (basic data modeling): a **fact** table holds events (each complaint is an event). A **dimension** table holds reference info (our list of 5 vehicles). Facts are big and grow; dimensions are small and stable.
- **DuckDB warehouse**: one `.duckdb` file holding all our tables. DuckDB can read a giant CSV/TSV file directly with one SQL command, which is why this phase is even possible on a laptop.

## Step-by-step walkthrough

> Plan: Days 1–2 pick vehicles + explore the API. Days 3–5 bulk flat files. Days 6–7 load into DuckDB. Days 8–9 the API refresh connector. Day 10 read 100 complaints. Days 11–12 the one-command rebuild + commit.

### Day 1 — Pick your 5 vehicles

Candidates with famous, well-documented 2018–2023 recalls (verify exact recall IDs and dates against the recalls API before committing):

1. **Chevrolet Bolt** — battery fire recalls, 2020–2021 (heavily documented)
2. A **Hyundai or Kia** model from the engine fire campaigns (e.g., a Sonata or Sorento year)
3. A **Honda or Toyota** model with a major fuel-pump recall
4. A **Ford** model with a known camera/brake recall
5. One **Tesla** model (e.g., Model 3) for high complaint volume and contrast

Selection rules from the master plan: each vehicle should have **>2,000 complaints**, at least one major recall with a clear "complaints existed before recall" window, and together they should cover diverse failure types (battery/fire, brakes, engine, electronics).

Record your choices in a small file `src/ingestion/vehicles.py`:

```python
# The 5 vehicles this whole project is built around.
# Each entry: make, model, and the model years we care about.
VEHICLES = [
    {"make": "CHEVROLET", "model": "BOLT EV",  "years": [2017, 2018, 2019, 2020, 2021]},
    {"make": "HYUNDAI",   "model": "SONATA",   "years": [2015, 2016, 2017, 2018, 2019]},
    {"make": "TOYOTA",    "model": "CAMRY",    "years": [2018, 2019, 2020]},
    {"make": "FORD",      "model": "F-150",    "years": [2018, 2019, 2020, 2021]},
    {"make": "TESLA",     "model": "MODEL 3",  "years": [2018, 2019, 2020, 2021]},
]
# NOTE: adjust models/years after you verify recall dates on Day 2.
# Makes/models are written in UPPERCASE because NHTSA data stores them that way.
```

### Day 2 — Explore the API by hand (learn JSON)

Install the one new library:

```sh
# Activate venv first, always
cd ~/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline
. .venv/bin/activate
pip install requests
```

Try one API call in a Python file `notebooks/phase1_api_explore.py`:

```python
import requests                          # the standard library for calling APIs

# The NHTSA complaints endpoint. Parameters go after the "?".
url = "https://api.nhtsa.gov/complaints/complaintsByVehicle"

# requests builds "?make=TESLA&model=MODEL 3&modelYear=2021" for us
params = {"make": "TESLA", "model": "MODEL 3", "modelYear": "2021"}

resp = requests.get(url, params=params, timeout=30)  # ask, wait max 30s
print(resp.status_code)                  # 200 means OK

data = resp.json()                       # parse the JSON text into Python dicts/lists
print(data["count"])                     # how many complaints matched
print(data["results"][0])                # the first complaint — a dict; read it!
```

Run it: `python notebooks/phase1_api_explore.py`

**Expected output:** `200`, a count (hundreds or more), then one complaint dict with fields like an ODI number, date fields, component, crash/fire flags, and a long free-text summary. **Read that dict slowly.** This is your raw material for the next 18 weeks.

Do the same with the recalls endpoint to verify your Day-1 vehicle choices:

```python
# Same idea, different endpoint — official recalls with dates
url = "https://api.nhtsa.gov/recalls/recallsByVehicle"
params = {"make": "CHEVROLET", "model": "BOLT EV", "modelYear": "2021"}
resp = requests.get(url, params=params, timeout=30)
for r in resp.json()["results"]:
    # print the recall campaign number, component, and report date
    print(r.get("NHTSACampaignNumber"), "|", r.get("Component"), "|", r.get("ReportReceivedDate"))
```

Confirm each of your 5 vehicles really has the famous recall. If one doesn't, swap it now — cheap today, expensive in Phase 7.

**If something goes wrong:**
- `429` status → you called too fast. Add `time.sleep(1)` between calls.
- `KeyError: 'results'` → print `data` and look at the actual keys; the structure may differ for empty results.
- SSL or connection errors → check your internet; try again; add `timeout=30` always.

### Days 3–4 — Download the bulk flat files (PRIMARY path)

The API gives slices; the backtest needs full history. NHTSA's Office of Defects Investigation (ODI) publishes everything as downloadable flat files. To find them: **search "NHTSA ODI flat files" or go to nhtsa.gov's data section.** You want:

- **`FLAT_CMPL.zip`** — ALL complaints ever filed (~1–2 GB uncompressed, tab-separated)
- **`FLAT_RCL.zip`** — ALL recalls (much smaller, tab-separated)

The same page documents the **schema** (column list) for each file. Save that schema info — you need the column names because the files have **no header row**.

```sh
# Make a place for the raw downloads (gitignored in Phase 0)
mkdir -p data/raw

# Download with curl. Replace <URL> with the real link you found on the NHTSA page.
# -L follows redirects, -o names the output file.
curl -L -o data/raw/FLAT_CMPL.zip "<URL-you-found-for-FLAT_CMPL.zip>"
curl -L -o data/raw/FLAT_RCL.zip  "<URL-you-found-for-FLAT_RCL.zip>"

# Unzip them in place
cd data/raw
unzip -o FLAT_CMPL.zip
unzip -o FLAT_RCL.zip
cd ../..

# Peek at the first 2 lines of the complaints file (it's huge — don't open it in an editor!)
head -n 2 data/raw/FLAT_CMPL.txt
```

**Expected output:** two very long lines with values separated by TAB characters: an ID, manufacturer, make, model, year, dates, Y/N flags, a component name, and a long complaint text near the end.

**If something goes wrong:**
- Download is slow → it's a big file; let it run. Use `timeout`/patience, not panic.
- `unzip: cannot find zipfile` → the download failed (maybe an HTML error page was saved). Check size with `ls -lh data/raw/` — the complaints zip should be hundreds of MB.
- Not enough disk space → you need roughly 4–5 GB free for zip + unzipped + database. Clean up first.

### Days 5–6 — Load the flat files into DuckDB

This is where DuckDB shines: it reads the giant file directly with SQL. Create `src/ingestion/load_flatfiles.py`:

```python
"""Load NHTSA bulk flat files into the DuckDB warehouse.

Idempotent: drops and rebuilds tables each run, so running twice is safe.
"""
import duckdb                            # our warehouse engine
from vehicles import VEHICLES            # the 5 chosen vehicles (same folder)

DB_PATH = "data/warehouse.duckdb"        # one file = the whole warehouse

# Column names for FLAT_CMPL — COPY THE EXACT LIST from the NHTSA schema
# document you saved on Day 3. The file has NO header row, so order matters.
# The list below shows the IDEA; replace with the official schema names/order.
CMPL_COLUMNS = [
    "CMPLID", "ODINO", "MFR_NAME", "MAKETXT", "MODELTXT", "YEARTXT",
    "CRASH", "FAILDATE", "FIRE", "INJURED", "DEATHS", "COMPDESC",
    "CITY", "STATE", "VIN", "DATEA", "LDATE", "MILES", "OCCURENCES",
    "CDESCR", "CMPL_TYPE", "POLICE_RPT_YN", "PURCH_DT", "ORIG_OWNER_YN",
    "ANTI_BRAKES_YN", "CRUISE_CONT_YN", "NUM_CYLS", "DRIVE_TRAIN",
    "FUEL_SYS", "FUEL_TYPE", "TRANS_TYPE", "VEH_SPEED", "DOT", "TIRE_SIZE",
    "LOC_OF_TIRE", "TIRE_FAIL_TYPE", "ORIG_EQUIP_YN", "MANUF_DT",
    "SEAT_TYPE", "RESTRAINT_TYPE", "DEALER_NAME", "DEALER_TEL",
    "DEALER_CITY", "DEALER_STATE", "DEALER_ZIP", "PROD_TYPE",
    "REPAIRED_YN", "MEDICAL_ATTN", "VEHICLES_TOWED_YN",
]

def main():
    con = duckdb.connect(DB_PATH)        # opens (or creates) the warehouse file

    # Build the "columns" argument DuckDB wants: {name: type}; VARCHAR = text.
    # We load everything as text first; cleaning/typing happens in Phase 2.
    cols = {name: "VARCHAR" for name in CMPL_COLUMNS}

    # Drop-and-rebuild = idempotent. Running twice never duplicates rows.
    con.execute("DROP TABLE IF EXISTS complaints_raw")
    con.execute(
        """
        CREATE TABLE complaints_raw AS
        SELECT * FROM read_csv(
            'data/raw/FLAT_CMPL.txt',    -- the giant file
            delim='\t',                  -- TAB-separated, not comma
            header=false,                -- the file has no header row
            columns=$cols,               -- our names + all-text types
            quote='',                    -- complaint text is not quoted
            ignore_errors=true           -- skip rare broken lines (count them later!)
        )
        """,
        {"cols": cols},
    )

    # Keep only our 5 vehicles -> a much smaller working table
    con.execute("DROP TABLE IF EXISTS complaints")
    # Build a SQL filter like: (MAKETXT='TESLA' AND MODELTXT='MODEL 3') OR (...)
    clauses = []
    for v in VEHICLES:
        clauses.append(
            f"(MAKETXT = '{v['make']}' AND MODELTXT = '{v['model']}')"
        )
    where = " OR ".join(clauses)         # join the 5 conditions with OR
    con.execute(f"CREATE TABLE complaints AS SELECT * FROM complaints_raw WHERE {where}")

    # Show the result so we instantly see whether it worked
    print(con.sql("SELECT MAKETXT, MODELTXT, COUNT(*) AS n FROM complaints GROUP BY 1, 2 ORDER BY n DESC"))
    con.close()

if __name__ == "__main__":
    main()
```

Run it (from the project root, with the venv active):

```sh
python src/ingestion/load_flatfiles.py
```

**Expected output:** after a minute or two of loading, a small table: your 5 vehicles with complaint counts — each ideally above 2,000. If a vehicle shows ~0 rows, the make/model spelling doesn't match the data (e.g., `"BOLT"` vs `"BOLT EV"`). Explore the real values:

```python
import duckdb
con = duckdb.connect("data/warehouse.duckdb")
# What model names exist for Chevrolet containing 'BOLT'?
print(con.sql("SELECT DISTINCT MODELTXT FROM complaints_raw WHERE MAKETXT='CHEVROLET' AND MODELTXT LIKE '%BOLT%'"))
```

Repeat the same pattern for `FLAT_RCL.txt` → a `recalls` table (get its column schema from the same NHTSA page). The recalls table is your future answer key — make sure the **recall date** and **campaign number** columns load correctly.

**If something goes wrong:**
- `Invalid Input Error` from `read_csv` → the line count or delimiter is off; double-check `delim='\t'`, `quote=''`, and the column count vs the schema doc. `ignore_errors=true` skips bad lines — but then run a count and note how many were skipped (honest evaluation, Rule #5).
- Wrong column alignment (e.g., city names appearing in the date column) → your column ORDER doesn't match the official schema. Fix the list.

### Days 7–8 — The API refresh connector (SECONDARY path)

The bulk file is a snapshot; new complaints arrive constantly. Write `src/ingestion/nhtsa_complaints.py` — a connector that pulls fresh complaints from the API for your 5 vehicles, with politeness built in:

```python
"""Refresh connector: pull recent complaints from the NHTSA API.

Secondary path. The bulk flat file (load_flatfiles.py) is the primary source.
Use this to refresh recent data and validate bulk-load counts.
"""
import time                              # for sleeping between requests
import requests
import duckdb
import pandas as pd
from vehicles import VEHICLES

API_URL = "https://api.nhtsa.gov/complaints/complaintsByVehicle"
DB_PATH = "data/warehouse.duckdb"

def fetch_vehicle_year(make: str, model: str, year: int) -> list[dict]:
    """Fetch all complaints for one (make, model, year). Retries on failure."""
    params = {"make": make, "model": model, "modelYear": str(year)}
    for attempt in range(3):             # try at most 3 times
        try:
            resp = requests.get(API_URL, params=params, timeout=30)
            if resp.status_code == 200:  # success
                return resp.json().get("results", [])
            # 429 = rate limited; 5xx = server trouble -> wait and retry
            time.sleep(2 ** attempt * 2) # backoff: 2s, 4s, 8s
        except requests.RequestException as e:   # network hiccup
            print(f"  attempt {attempt + 1} failed: {e}")
            time.sleep(2 ** attempt * 2)
    print(f"  GAVE UP on {make} {model} {year}")
    return []                            # empty list, never crash the whole run

def main():
    rows = []                            # collect every complaint dict here
    for v in VEHICLES:                   # loop over our 5 vehicles
        for year in v["years"]:          # and each model year
            print(f"Fetching {v['make']} {v['model']} {year} ...")
            results = fetch_vehicle_year(v["make"], v["model"], year)
            for r in results:
                r["_make"] = v["make"]   # tag each row with what we asked for
                r["_model"] = v["model"]
                r["_year"] = year
            rows.extend(results)         # add this batch to the pile
            time.sleep(1)                # politeness pause = no rate limiting

    df = pd.json_normalize(rows)         # flatten list-of-dicts into a table
    print(f"Fetched {len(df)} complaints from the API")

    con = duckdb.connect(DB_PATH)
    con.execute("DROP TABLE IF EXISTS complaints_api")   # idempotent rebuild
    con.execute("CREATE TABLE complaints_api AS SELECT * FROM df")
    con.close()

if __name__ == "__main__":
    main()
```

Run: `python src/ingestion/nhtsa_complaints.py`

**Expected output:** one "Fetching..." line per vehicle-year, then a total count, no crashes. Then **validate**: compare API counts against the bulk-load counts for a recent year. They should be close (the API may have newer records than the flat-file snapshot). Differences are normal — write down what you find.

Write `src/ingestion/nhtsa_recalls.py` the same way against `https://api.nhtsa.gov/recalls/recallsByVehicle` (no `years` loop needed if the endpoint requires year — keep the same triple loop), storing into a `recalls_api` table.

### Day 9 — READ 100 RAW COMPLAINTS (mandatory)

This step is in the master plan in bold. Do not skip it.

```python
import duckdb
con = duckdb.connect("data/warehouse.duckdb")
# Pull 100 random complaint texts for one vehicle
rows = con.sql("""
    SELECT ODINO, COMPDESC, CDESCR        -- id, component, full text
    FROM complaints
    WHERE MAKETXT = 'CHEVROLET'
    USING SAMPLE 100                      -- 100 random rows
""").fetchall()
for odino, comp, text in rows:
    print("=" * 70)
    print(f"[{odino}] {comp}")
    print(text)
```

Read all 100, slowly. Keep notes in `docs/notes_phase1_reading.md`: misspellings, ALL-CAPS rage, duplicate stories, vague vs precise reports, scary fire/crash stories. You will *viscerally* understand why this product needs to exist — and Phase 2's EDA questions will write themselves.

### Day 10 — One command rebuilds everything

Tie it together in a tiny script `src/ingestion/rebuild_all.sh`:

```sh
#!/bin/sh
# Rebuild the whole warehouse from scratch. The "done when" of Phase 1.
set -e                                   # stop immediately if any step fails
echo "1/3 Loading bulk flat files..."
python src/ingestion/load_flatfiles.py
echo "2/3 Refreshing complaints from API..."
python src/ingestion/nhtsa_complaints.py
echo "3/3 Refreshing recalls from API..."
python src/ingestion/nhtsa_recalls.py
echo "Done. Warehouse rebuilt."
```

```sh
chmod +x src/ingestion/rebuild_all.sh    # make it executable
sh src/ingestion/rebuild_all.sh          # run it end-to-end
```

Then prove the final "done when" query works:

```python
import duckdb
con = duckdb.connect("data/warehouse.duckdb")
# Complaints per month for one vehicle — DATEA is the received date (YYYYMMDD text)
print(con.sql("""
    SELECT substr(DATEA, 1, 6) AS yyyymm,   -- first 6 chars = year+month
           COUNT(*) AS n_complaints
    FROM complaints
    WHERE MAKETXT = 'CHEVROLET' AND MODELTXT LIKE '%BOLT%'
    GROUP BY yyyymm
    ORDER BY yyyymm
"""))
```

Commit your work:

```sh
git add -A
git commit -m "Phase 1: NHTSA bulk + API ingestion into DuckDB, 5 vehicles selected"
```

(The data itself is gitignored — only code and notes are committed. Good.)

## Self-test checkpoint

1. Why are the bulk flat files the primary path and the API the secondary?
2. What is JSON, and what Python types do `{}` and `[]` map to?
3. What does "idempotent" mean, and how do our scripts achieve it?
4. What is HTTP 429, and what two things does our connector do about it?
5. What is a tab-separated file, and why did we pass `header=false` to DuckDB?
6. Which table is the "answer key" for the Phase 7 backtest, and why?
7. Name three real things you saw while reading the 100 complaints.

<details>
<summary>Answers</summary>

1. The backtest needs full multi-year history — that's the bulk files. The API is for refreshing recent data and validating counts.
2. The text format APIs answer in. `{}` → dict, `[]` → list.
3. Running it twice gives the same end state. We drop and rebuild tables each run, so no duplicates pile up.
4. "Too many requests" (rate limited). We sleep 1s between calls and retry with exponential backoff (2s, 4s, 8s).
5. Columns separated by TAB characters; the NHTSA files have no header row, so we supply column names from the official schema document.
6. The recalls table — it has official recall dates, so we can measure if our alerts came before them.
7. Your own answer — e.g., misspellings, ALL CAPS, duplicates, vague reports, fire stories. If you can't answer this, go back and actually read them.

</details>

## Common beginner mistakes

1. **Hammering the API in a tight loop with no sleep.** You get `429` errors and possibly blocked. Always pause between requests.
2. **Trusting make/model spellings.** `"BOLT"` vs `"BOLT EV"` vs `"BOLT EUV"` are different rows. Always check `SELECT DISTINCT MODELTXT ...` against the real data.
3. **Opening `FLAT_CMPL.txt` in an editor.** It's 1–2 GB; the editor will freeze. Use `head`, or query it through DuckDB.
4. **Appending instead of rebuilding.** Run the loader twice with `INSERT` and you have every row twice. Drop-and-rebuild (or proper deduplication) keeps it idempotent.
5. **Skipping the schema document.** Guessed column names = city names in the date column = silent garbage downstream. Copy the official column order exactly.
6. **Skipping the 100-complaints reading.** It feels optional. It is not. It's where your data intuition — and your interview stories — come from.

## Definition of done

- [ ] 5 vehicles chosen, recall IDs/dates verified via the recalls API, recorded in `src/ingestion/vehicles.py`.
- [ ] `FLAT_CMPL` and `FLAT_RCL` downloaded, loaded into DuckDB; `complaints` table filtered to your 5 vehicles (>2,000 complaints each ideally).
- [ ] `src/ingestion/nhtsa_complaints.py` and `nhtsa_recalls.py` work as API refresh connectors with sleep + retry.
- [ ] One command (`sh src/ingestion/rebuild_all.sh`) rebuilds everything from scratch.
- [ ] "Complaints per month for vehicle X" runs in SQL.
- [ ] You read 100 raw complaints and kept notes.
- [ ] Everything committed; data files stay gitignored.

## What's next

Open `phase2_eda.md` — time to actually understand the data you just collected.
