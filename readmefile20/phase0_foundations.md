# Phase 0 — Foundations: Python, Pandas, SQL, Git, and a Clean Repo

**Part of Master Plan v2 — Phase 0 (Weeks 1–2)**

---

## What you will achieve

By the end of these two weeks you will:

- Write basic Python with confidence: functions, lists, dicts, loops, comprehensions.
- Load, filter, group, and merge data with **pandas**.
- Run SQL queries on files using **DuckDB**.
- Understand and use your **virtual environment** (`.venv`) and **git**.
- Clean up the messy repo: archive old code you can't explain into `legacy/`, delete junk, and start a fresh `src/` that is 100% yours.
- Answer cold (no notes): "list vs dict — when do you use each?" and "total sales per month per region — in pandas AND in SQL."

## Why this matters

The whole project ends with one sentence: *"My system flagged real vehicle defects before the official government recalls."* You cannot build that on shaky basics. Every later phase (ingestion, EDA, ML, backtesting) is just Python + pandas + SQL used in smarter ways.

Also: **Rule #1 of the master plan is "no code you can't explain."** Right now the repo contains 47 Python files you did not write. In an interview, that code is a landmine — one question about it and the project works against you. Today we move it out of the way, honestly, into `legacy/`.

## Concepts explained simply

- **Python**: the programming language we use for everything. Think of it as the kitchen where all cooking happens.
- **Variable**: a named box that holds a value. `count = 5` puts the number 5 in a box named `count`.
- **List**: an ordered row of boxes. Like a queue at a shop — position matters, duplicates allowed. `["brake", "engine", "brake"]`.
- **Dict (dictionary)**: a labeled cabinet. You don't ask "give me item #3", you ask "give me the item labeled 'brake'". `{"brake": 120, "engine": 45}`. Use a **list** when order matters and you loop through everything. Use a **dict** when you look things up by name/key.
- **Function**: a recipe you write once and reuse. Input goes in, result comes out.
- **Comprehension**: a one-line shortcut to build a list. `[x * 2 for x in numbers]` means "a new list where every number is doubled."
- **pandas**: a Python library for tables. A **DataFrame** is like an Excel sheet living inside Python — rows, columns, and powerful operations on them.
- **groupby**: "split the table into groups, then summarize each group." Like sorting receipts into piles by month, then totaling each pile.
- **SQL**: a language for asking questions about tables. "SELECT, FROM, WHERE, GROUP BY" — it reads almost like English.
- **DuckDB**: a tiny database that lives in a single file on your laptop. No server, no setup. It speaks SQL and reads CSV/Parquet files directly. Think of it as "SQLite for data analysis."
- **Virtual environment (venv)**: a private toolbox for one project. Packages you install go into the project's `.venv` folder, not into your whole computer. This stops projects from breaking each other.
- **git**: a save-game system for code. Every **commit** is a snapshot you can return to. **GitHub** is the online backup of those snapshots.
- **`.gitignore`**: a list of files git should pretend don't exist (big data files, secrets, `.venv`).
- **`.DS_Store`**: a junk file macOS creates in every folder. Harmless, but it should never be in git.

## Step-by-step walkthrough

> Work 2–3 hours per day. Days 1–3 are repo cleanup. Days 4–14 are learning. You can mix them if you prefer.

### Day 1 — Wake up the environment and learn the terminal basics

Open the terminal in Zed (or Terminal.app). First, go to the project and activate the venv:

```sh
# Go into the project folder
cd ~/DeveloperFolder/Code/ai_rca_platform/quality-intelligence-pipeline

# Activate the virtual environment (your private toolbox)
. .venv/bin/activate

# Check which Python is active — it must point INSIDE .venv
which python
```

**Expected output:** the `which python` line should print a path ending in `quality-intelligence-pipeline/.venv/bin/python`. Your prompt may now show `(.venv)` at the start.

Try Python interactively:

```sh
# Start the Python interactive shell
python
```

Inside Python, type these one by one:

```python
# A variable: a named box holding a value
make = "Chevrolet"

# A list: ordered collection, looked up by position (starts at 0)
components = ["brakes", "battery", "engine"]
print(components[0])          # prints "brakes" — position 0 is the first item

# A dict: looked up by key (a label), not position
complaint_counts = {"brakes": 120, "battery": 300}
print(complaint_counts["battery"])   # prints 300

# A loop: do something for every item
for c in components:
    print(c.upper())          # prints BRAKES, BATTERY, ENGINE

# A comprehension: build a new list in one line
lengths = [len(c) for c in components]
print(lengths)                # prints [6, 7, 6] — length of each word

# Exit Python
exit()
```

**If something goes wrong:**
- `command not found: python` → the venv is not active. Run `. .venv/bin/activate` again. Note: on `sh`, use `.` (a dot and a space), not `source`.
- `No such file or directory: .venv/bin/activate` → you are in the wrong folder. Run `pwd` to see where you are, then `cd` to the project.

### Day 2 — Repo cleanup part 1: archive, don't delete

The repo has old sophisticated code you did not write. We **move** it to `legacy/` so you can mine it for ideas later. We **delete** only true junk and the synthetic data (the master plan says the synthetic path is deleted, not deprecated).

First, look at what exists:

```sh
# List the project contents (-a shows hidden files like .DS_Store)
ls -a
```

Now do the archive moves. Run these one at a time and read each output:

```sh
# Make the legacy folders
mkdir -p legacy/src_v1_scaffold legacy/notebooks_v1

# Move the old src you didn't write (47 files: agents, ml_runtime, knowledge,
# ledger, api, nlp, ai/claude_client.py, data/warehouse.py ...)
mv src legacy/src_v1_scaffold

# Move the old notebooks you can't explain yet
mv eda.ipynb vectorization.ipynb clustering.ipynb severity_prediction.ipynb Feature_engineering.ipynb text_preprocessing.ipynb legacy/notebooks_v1/ 2>/dev/null

# Check where those notebooks actually live first if the move fails:
# they may be inside a notebooks/ folder. Adjust the paths if needed.
```

**If something goes wrong:**
- `mv: rename ... No such file or directory` → that file is somewhere else. Find it with `find . -name "*.ipynb" -not -path "./.venv/*"` and move from the real path.
- After moving `src`, the result must be `legacy/src_v1_scaffold/` containing folders like `agents/`, `ml_runtime/` etc. Check with `ls legacy/src_v1_scaffold`.

### Day 3 — Repo cleanup part 2: delete junk, fresh start

Now delete the things that are truly junk or banned by the plan:

```sh
# 1. The "untitled folder" that contains only .DS_Store — pure junk
rm -rf "untitled folder"

# 2. The nested empty duplicate directory — an accident
rm -rf quality-intelligence-pipeline

# 3. Synthetic data — the master plan says delete, not deprecate
rm -rf data/synthetic
rm -f data/raw/tickets.csv

# 4. Charts made from synthetic data + the old marketing site inside it.
#    The plan cut the marketing site ("zero hiring signal").
#    If you feel unsure, archive instead of delete:
mkdir -p legacy
mv eda_charts legacy/eda_charts_v1

# 5. Remove macOS junk files everywhere (but not inside .venv)
find . -name ".DS_Store" -not -path "./.venv/*" -delete
```

> Leave `dashboard/` alone for now. It will be replaced in Phase 9.

Create the fresh skeleton that is fully yours:

```sh
# Fresh source folder — only code YOU write goes here from now on
mkdir -p src tests notebooks data/raw data/processed data/cache

# An empty __init__.py marks src as a Python package
touch src/__init__.py
```

Update `.gitignore`. Open it in Zed and make sure these lines exist (add them if missing):

```gitignore
# Virtual environment — never commit installed packages
.venv/

# Data files — too big for git, re-downloadable anyway
data/raw/
data/processed/
data/cache/
*.duckdb
*.db

# macOS junk
.DS_Store

# Python cache
__pycache__/
*.pyc
```

Commit the cleanup:

```sh
# See what changed
git status

# Stage everything
git add -A

# Snapshot it with a clear message
git commit -m "Phase 0: archive v1 scaffold to legacy/, remove synthetic data and junk, fresh src/"
```

**Expected output:** `git status` after the commit says "nothing to commit, working tree clean."

**If something goes wrong:**
- `git status` shows thousands of `.venv` files → your `.gitignore` is missing `.venv/`. Add it, then run `git rm -r --cached .venv` and commit again.
- You deleted something by mistake → if it was committed before, recover it: `git checkout HEAD -- path/to/file`.

### Days 4–8 — Kaggle micro-courses (Python + Pandas)

Do Kaggle's free **"Python"** and **"Pandas"** micro-courses (search "Kaggle Learn"). Together they are about 15 hours. They run in the browser — no setup needed. Do every exercise yourself. Do not copy answers; the typing is the learning.

- Days 4–5: Kaggle "Python" course (functions, booleans, lists, loops, dicts, strings).
- Days 6–8: Kaggle "Pandas" course (creating/reading data, indexing, summary functions, grouping, data types, renaming/combining).

### Days 9–11 — Pandas practice on your own machine

Install pandas and DuckDB in your venv:

```sh
# Make sure the venv is active first
. .venv/bin/activate

# Install the two libraries this phase needs
pip install pandas duckdb
```

Create a practice file `notebooks/phase0_practice.py` and type this in (every line commented — read the comments):

```python
import pandas as pd                      # pandas, always imported as pd

# Build a tiny fake sales table by hand — a dict of column-name -> values
df = pd.DataFrame({
    "month":  ["Jan", "Jan", "Feb", "Feb", "Feb", "Mar"],   # month of sale
    "region": ["East", "West", "East", "West", "East", "West"],  # sales region
    "sales":  [100, 150, 200, 50, 120, 300],                 # amount sold
})

print(df)                                # show the whole table
print(df.shape)                          # (rows, columns) -> (6, 3)
print(df["sales"].sum())                 # total of one column -> 920

# FILTER: keep only rows where region is East
east = df[df["region"] == "East"]        # boolean mask selects matching rows
print(east)

# GROUPBY: total sales per month per region — THE Phase 0 exam question
totals = df.groupby(["month", "region"])["sales"].sum()
print(totals)                            # one summed row per (month, region) pair

# MERGE: join a second table onto the first by a shared column
managers = pd.DataFrame({
    "region":  ["East", "West"],         # the join key
    "manager": ["Asha", "Bo"],           # extra info to attach
})
joined = df.merge(managers, on="region") # like SQL JOIN: match rows on region
print(joined)                            # now every sale row has its manager
```

Run it:

```sh
python notebooks/phase0_practice.py
```

**Expected output:** the table prints, then `(6, 3)`, then `920`, then the East-only rows, then a grouped total like `Feb/East 320`, then the joined table with a `manager` column.

**If something goes wrong:**
- `ModuleNotFoundError: No module named 'pandas'` → venv not active, or `pip install` ran in a different environment. Activate, reinstall.
- `KeyError: 'region'` → typo in a column name. Column names are exact, case-sensitive strings.

### Days 12–13 — SQL via DuckDB

Same question, now in SQL. Add this to a new file `notebooks/phase0_sql.py`:

```python
import duckdb                            # the tiny in-file database
import pandas as pd

# Same tiny table as before
df = pd.DataFrame({
    "month":  ["Jan", "Jan", "Feb", "Feb", "Feb", "Mar"],
    "region": ["East", "West", "East", "West", "East", "West"],
    "sales":  [100, 150, 200, 50, 120, 300],
})

# DuckDB can query a pandas DataFrame directly by its variable name!
result = duckdb.sql("""
    SELECT month,                        -- the columns to show
           region,
           SUM(sales) AS total_sales     -- add up sales inside each group
    FROM df                              -- the pandas table above
    GROUP BY month, region               -- one output row per (month, region)
    ORDER BY month, region               -- sort the result for readability
""").df()                                # .df() converts the answer back to pandas

print(result)
```

Run it with `python notebooks/phase0_sql.py`. **Expected output:** the same totals as the pandas groupby — that is the point. Two languages, one answer.

SQL ideas to memorize:
- `SELECT` = which columns. `FROM` = which table. `WHERE` = filter rows. `GROUP BY` = make piles. `SUM/COUNT/AVG` = summarize each pile. `ORDER BY` = sort.

**If something goes wrong:**
- `Catalog Error: Table 'df' does not exist` → the DataFrame must be a variable in the same Python scope before you call `duckdb.sql`.

### Day 14 — README stub + final commit

Create a short `README.md` at the project root (replace any old one):

```markdown
# Quality Intelligence Pipeline

An AI system that reads real NHTSA vehicle complaints, detects emerging
failure patterns, and proves it works by backtesting against official
recall dates.

Status: Phase 0 complete — clean repo, foundations learned.
Master plan: see `implementation_plan.md`.
```

```sh
git add -A
git commit -m "Phase 0 complete: foundations practiced, README stub"
```

## Self-test checkpoint

Answer these cold — no notes, no Google. Then check the answers at the bottom.

1. When do you use a list, and when a dict?
2. What does `df.groupby(["month", "region"])["sales"].sum()` return, in plain words?
3. Write the SQL for "total sales per month per region" from a table `sales_table`.
4. What is a virtual environment, and why does this project have one?
5. What does `.gitignore` do, and name three things this project ignores.
6. Why did we MOVE the old `src/` to `legacy/` instead of deleting it?
7. What is the difference between `git add` and `git commit`?

<details>
<summary>Answers (open only after answering out loud)</summary>

1. List: ordered items, accessed by position, you usually loop over all of them. Dict: items labeled by a key, accessed by name, fast lookup.
2. One total per (month, region) pair — the table is split into piles by month and region, and sales are summed inside each pile.
3. `SELECT month, region, SUM(sales) FROM sales_table GROUP BY month, region;`
4. A private folder of installed packages for one project, so projects don't break each other. Ours is `.venv/`.
5. It lists files git must not track. We ignore `.venv/`, `data/raw|processed|cache/`, `*.duckdb`/`*.db`, `.DS_Store`, `__pycache__/`.
6. It may contain useful ideas to mine later, but right now we can't explain it — and Rule #1 forbids code we can't explain in our active `src/`.
7. `add` stages changes (puts them in the box); `commit` takes the snapshot (seals and labels the box).

</details>

## Common beginner mistakes

1. **Installing packages without activating the venv.** Then `python` can't find them. Always `. .venv/bin/activate` first; verify with `which python`.
2. **Committing `.venv/` or data files to git.** The repo becomes gigabytes. Fix `.gitignore` before your first `git add -A`.
3. **Copy-pasting Kaggle solutions.** You'll pass the exercise and fail the interview. Type everything; break it; fix it.
4. **Confusing `df["col"]` (a column) with `df[df["col"] == x]` (filtered rows).** The first selects a column; the second uses a true/false mask to select rows.
5. **Deleting instead of archiving.** Old scaffold code goes to `legacy/`. Only junk (`.DS_Store`, `untitled folder/`, nested duplicates) and synthetic data are deleted.
6. **Using `source` in `sh`.** macOS `sh` wants `. .venv/bin/activate` (dot + space). `source` works in zsh/bash but may fail in plain `sh`.

## Definition of done

- [ ] Old `src/` moved to `legacy/src_v1_scaffold/`; old notebooks in `legacy/notebooks_v1/`.
- [ ] `untitled folder/`, nested `quality-intelligence-pipeline/` dir, `data/synthetic/`, `data/raw/tickets.csv`, and `.DS_Store` files removed; `eda_charts/` (with the marketing site) archived or deleted.
- [ ] Fresh `src/__init__.py`, `tests/`, `notebooks/`, `data/` folders exist.
- [ ] `.gitignore` covers `.venv/`, `data/raw/`, `data/processed/`, `data/cache/`, `*.duckdb`, `*.db`.
- [ ] `README.md` stub committed; `git status` is clean.
- [ ] Kaggle Python + Pandas micro-courses finished.
- [ ] You can answer cold: list vs dict; total sales per month per region in pandas AND SQL.

## What's next

Open `phase1_ingestion.md` — time to download real NHTSA complaint data and put it in DuckDB.
