# The ML Engineer / Data Analyst Interview Question Bible

**Tuned to your resume** — Rahul Kumar Singh, B.Tech CSE (2020–2024), 1+ year Data Analyst
experience (Crio.do, Gnixar, Opac Games), currently building an AI Product Quality
Intelligence Platform (NHTSA + Claude).

> 400+ questions, organized by topic. Each question is followed by what it tests and
> how to approach it. For project-specific questions, I cite the exact project from
> your resume so you know what to revise.

---

## Table of Contents

0.  [How to use this guide](#how-to-use-this-guide)
1.  [SQL — 70 questions](#1-sql--70-questions)
2.  [Python core — 45 questions](#2-python-core--45-questions)
3.  [Pandas & NumPy — 35 questions](#3-pandas--numpy--35-questions)
4.  [Statistics & Probability — 40 questions](#4-statistics--probability--40-questions)
5.  [Machine Learning fundamentals — 60 questions](#5-machine-learning-fundamentals--60-questions)
6.  [Deep Learning basics — 25 questions](#6-deep-learning-basics--25-questions)
7.  [Project deep dive — Opac Games (App analytics)](#7-project-deep-dive--opac-games)
8.  [Project deep dive — InsightFlow (Data Warehouse)](#8-project-deep-dive--insightflow-data-warehouse)
9.  [Project deep dive — ZestyEats (Food delivery analytics)](#9-project-deep-dive--zestyeats)
10. [Project deep dive — Netflix Recommendation System](#10-project-deep-dive--netflix-recommendation)
11. [Project deep dive — AI RCA Platform (your new project)](#11-project-deep-dive--ai-rca-platform-current)
12. [Power BI & Tableau — 25 questions](#12-power-bi--tableau--25-questions)
13. [ETL & Data Engineering — 25 questions](#13-etl--data-engineering--25-questions)
14. [System design — 15 questions](#14-system-design--15-questions)
15. [Case studies & guesstimates — 20 questions](#15-case-studies--guesstimates--20-questions)
16. [Behavioral / soft-skill — 20 questions](#16-behavioral--soft-skill--20-questions)
17. [Resume-specific questions they will ask](#17-resume-specific-questions-they-will-ask)
18. [Common mistakes Indian candidates make in interviews](#18-common-mistakes-indian-candidates-make)
19. [Resources for further prep](#19-resources-for-further-prep)

---

## How to use this guide

- **Don't try to memorize.** For each question, internalize the *approach* and the
  *trade-off*. Interviewers can tell the difference.
- **For project questions, rehearse the story out loud**, not in your head. 5 minutes
  per project, STAR format (Situation, Task, Action, Result) with a number attached.
- **For every technical answer, end with one sentence about trade-offs** ("we used
  X because Y, the trade-off was Z"). That's the line that signals senior thinking.
- **Be honest about what you don't know.** "I haven't worked with that in production,
  but here's how I'd think about it" beats bluffing every time.
- **For SQL, the 70 questions in Section 1 are the bare minimum.** Do at least 30
  hands-on LeetCode / HackerRank SQL problems on top of this.

---

## 1. SQL — 70 questions

> SQL is the single highest-leverage skill for any data role. 70% of your screening
> round will be SQL. Practice writing queries on paper or a scratchpad, not just
> running them — interviewers often give you a shared editor with no execution.

### A. Fundamentals (Q1–Q10)

**Q1. What is the difference between WHERE and HAVING?**
- *Tests:* Basic filter understanding.
- *Approach:* WHERE filters rows **before** aggregation; HAVING filters **groups
  after** GROUP BY. You can't use aggregate functions in WHERE.

**Q2. Explain the order of execution of a SQL query.**
- *Tests:* Mental model of how a DB actually processes your query.
- *Approach:* FROM → WHERE → GROUP BY → HAVING → SELECT → DISTINCT → ORDER BY →
  LIMIT/OFFSET. Knowing this is why you can debug "why doesn't my alias work in
  WHERE" — because SELECT runs after WHERE.

**Q3. What's the difference between UNION and UNION ALL?**
- *Tests:* Set operation understanding.
- *Approach:* UNION removes duplicates (extra sort/hash step, slower), UNION ALL
  keeps them. Use UNION ALL when you know there are no dups or you don't care.

**Q4. What is a PRIMARY KEY vs UNIQUE constraint?**
- *Tests:* Schema design basics.
- *Approach:* PK is unique + NOT NULL + only one per table + clustered index by
  default. UNIQUE allows NULLs (one in most DBs) and you can have many per table.

**Q5. What is a FOREIGN KEY? What happens when you try to insert a value that doesn't exist in the parent table?**
- *Tests:* Referential integrity.
- *Approach:* FK enforces that a value in column A exists in column B of another
  table. Insert fails (or CASCADE/SET NULL/SET DEFAULT if defined).

**Q6. What's the difference between DELETE, TRUNCATE, and DROP?**
- *Tests:* DDL vs DML understanding.
- *Approach:* DELETE = DML, row-by-row, can be rolled back, fires triggers. TRUNCATE
  = DDL, removes all rows, faster, can't be filtered. DROP = removes the table
  itself.

**Q7. What are ACID properties?**
- *Tests:* Transaction fundamentals.
- *Approach:* Atomicity (all or nothing), Consistency (valid state), Isolation
  (concurrent transactions don't interfere), Durability (committed = persisted).

**Q8. Explain the different types of JOINs with a Venn diagram.**
- *Tests:* Most-asked SQL question in data interviews.
- *Approach:* INNER = intersection. LEFT = all from left + matching right (NULLs
  for non-matches). RIGHT = mirror. FULL OUTER = all from both. CROSS = cartesian
  product. SELF = join to itself.

**Q9. What is the difference between RANK(), DENSE_RANK(), and ROW_NUMBER()?**
- *Tests:* Window function mastery.
- *Approach:* All three assign a number to each row in a partition. ROW_NUMBER =
  unique sequential, no ties. RANK = ties get same rank, next rank skipped (1,2,2,4).
  DENSE_RANK = ties get same rank, no gap (1,2,2,3).

**Q10. What is a CTE and why would you use it over a subquery?**
- *Tests:* Readability and modularity.
- *Approach:* CTE = `WITH cte AS (...)` named subquery. Pros: readable, reusable
  in same query, recursive CTEs possible. Cons: in some engines (older MySQL) it's
  just a syntactic rewrite, not materialized.

### B. Aggregates & grouping (Q11–Q20)

**Q11. Write a query to find the second-highest salary per department.**
- *Tests:* Window functions / subquery fluency.
- *Approach:* `DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) = 2`, or
  `MAX(salary) WHERE salary < MAX(salary)` per dept.

**Q12. Find all departments where the average salary is greater than the company-wide average.**
- *Tests:* Subquery + HAVING.
- *Approach:* `SELECT dept, AVG(salary) FROM emp GROUP BY dept HAVING AVG(salary) > (SELECT AVG(salary) FROM emp)`.

**Q13. Find users who logged in 3 or more consecutive days.**
- *Tests:* Date / window reasoning.
- *Approach:* Self-join on dates that differ by 1, or use `LAG`/`LEAD` to detect
  streaks, or use the "row_number minus date" trick to find consecutive groups.

**Q14. Compute a running total (cumulative sum) of sales by date.**
- *Tests:* Window function.
- *Approach:* `SUM(amount) OVER (ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`.

**Q15. Calculate the 7-day moving average of daily active users.**
- *Tests:* Window frame.
- *Approach:* `AVG(dau) OVER (ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`.

**Q16. Find the percentage of total revenue each product contributes (no window function version).**
- *Tests:* Aggregate subquery.
- *Approach:* `SELECT product, SUM(sales) / (SELECT SUM(sales) FROM orders) * 100 FROM orders GROUP BY product`.

**Q17. Pivot a rows-to-columns transformation.**
- *Tests:* `CASE WHEN` aggregation.
- *Approach:* `SELECT user, SUM(CASE WHEN month='Jan' THEN sales END) AS Jan, ...`. Or `PIVOT` (SQL Server / Snowflake / Oracle).

**Q18. Find the top 3 products by revenue in each category.**
- *Tests:* `ROW_NUMBER` / `RANK` + filter.
- *Approach:* CTE with `ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC)`, then `WHERE rn <= 3`.

**Q19. Find customers who placed orders in 3 different months.**
- *Tests:* GROUP BY + HAVING + DISTINCT counting.
- *Approach:* `SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(DISTINCT DATE_TRUNC('month', order_date)) >= 3`.

**Q20. Explain `GROUP BY` vs `DISTINCT`. When are they equivalent?**
- *Tests:* Precision.
- *Approach:* `SELECT DISTINCT col` and `SELECT col GROUP BY col` return the same
  result. But GROUP BY is required when you also need aggregates (`COUNT(col)` per
  group). DISTINCT applies to the whole SELECT list.

### C. Window functions deep dive (Q21–Q35)

**Q21. Explain `LAG` and `LEAD`. Give a real use case.**
- *Tests:* Practical window function use.
- *Approach:* LAG(col, n) = value n rows before in partition. LEAD = n rows after.
  Use case: month-over-month growth, year-over-year comparison without self-join.

**Q22. What's the difference between `ROWS BETWEEN` and `RANGE BETWEEN`?**
- *Tests:* Advanced window frames.
- *Approach:* ROWS = physical row count. RANGE = logical range based on ORDER BY
  value (e.g., all rows with the same date). Most of the time you want ROWS.

**Q23. How do you find the first and last value in each group using window functions?**
- *Tests:* `FIRST_VALUE` / `LAST_VALUE`.
- *Approach:* `FIRST_VALUE(col) OVER (PARTITION BY g ORDER BY t)`. LAST_VALUE needs
  the right frame or it returns the current row — use `ROWS BETWEEN UNBOUNDED
  PRECEDING AND UNBOUNDED FOLLOWING`.

**Q24. Find the longest streak of consecutive logins for each user.**
- *Tests:* Recursive logic in SQL.
- *Approach:* Use the `date - row_number()` gap-and-island trick to group
  consecutive days, then group by user + island to count.

**Q25. Compute the cohort retention: % of users from Jan cohort active in Feb, Mar, ...**
- *Tests:* Date arithmetic + cohort analysis (used heavily in product analytics).
- *Approach:* CTE with first-month per user, then self-join / LEFT JOIN to later
  months, count active users per offset.

**Q26. What's a `QUALIFY` clause?**
- *Tests:* Modern SQL (Snowflake, BigQuery, Databricks).
- *Approach:* Like HAVING but for window functions. Filter the output of a window
  function without wrapping in another CTE.

**Q27. Find the top 1 row per group without using window functions.**
- *Tests:* Subquery fluency.
- *Approach:* Correlated subquery: `WHERE NOT EXISTS (SELECT 1 FROM t2 WHERE t2.group = t1.group AND t2.val > t1.val)`.

**Q28. Find the gap between the current row's date and the previous row's date per user.**
- *Tests:* LAG with date math.
- *Approach:* `LAG(date) OVER (PARTITION BY user ORDER BY date)`, then `date - prev_date`.

**Q29. What's the difference between `NTILE(4)` and `QUARTILE`?**
- *Tests:* Bucket functions.
- *Approach:* NTILE(4) assigns each row to one of 4 buckets, dividing the rows as
  evenly as possible. Useful for percentile-based analysis.

**Q30. Calculate session duration from a clickstream log.**
- *Tests:* LAG + timediff (real analytics question).
- *Approach:* `event_time - LAG(event_time) OVER (PARTITION BY user, session_id ORDER BY event_time)`.

**Q31. Find the 3rd highest salary without using LIMIT/OFFSET.**
- *Tests:* Subquery depth.
- *Approach:* `SELECT MAX(salary) FROM emp WHERE salary < (SELECT MAX(salary) FROM emp WHERE salary < (SELECT MAX(salary) FROM emp))`.

**Q32. What does `COUNT(*)` vs `COUNT(col)` vs `COUNT(DISTINCT col)` count?**
- *Tests:* NULL handling.
- *Approach:* `COUNT(*)` = all rows including NULLs. `COUNT(col)` = non-NULL values
  of col. `COUNT(DISTINCT col)` = unique non-NULL values.

**Q33. How would you deduplicate a table keeping the latest row per key?**
- *Tests:* ROW_NUMBER in real settings.
- *Approach:* `ROW_NUMBER() OVER (PARTITION BY key ORDER BY updated_at DESC)`, then
  `WHERE rn = 1`.

**Q34. Write a query to find users who made a purchase every single month for the last 6 months.**
- *Tests:* Date + HAVING combo.
- *Approach:* CTE with months where user had a purchase, then `GROUP BY user
  HAVING COUNT(DISTINCT month) = 6 AND MAX(month) = current month`.

**Q35. Explain correlated subqueries. Are they slow?**
- *Tests:* Performance reasoning.
- *Approach:* Correlated subquery runs once per outer row — can be very slow on
  large data. Often replaceable with a JOIN + window function. Modern planners
  sometimes optimize them away.

### D. Joins & set operations (Q36–Q45)

**Q36. Write a query to find employees who don't have a department.**
- *Tests:* LEFT JOIN + IS NULL pattern.
- *Approach:* `SELECT e.* FROM emp e LEFT JOIN dept d ON e.dept_id = d.id WHERE d.id IS NULL`.

**Q37. Find pairs of customers who have the same email domain.**
- *Tests:* Self-join on derived value.
- *Approach:* Self-join on `SUBSTRING_INDEX(email, '@', -1)` with `c1.id < c2.id`
  to avoid duplicates and self-pairs.

**Q38. What's a CROSS JOIN used for?**
- *Tests:* Use-case understanding.
- *Approach:* Cartesian product. Real uses: generate a date spine, generate all
  user-product combinations for matrix analysis, scaffold test data.

**Q39. Find the manager of each employee (self-join).**
- *Tests:* Self-join fluency.
- *Approach:* `SELECT e.name, m.name AS manager FROM emp e LEFT JOIN emp m ON e.manager_id = m.id`.

**Q40. What's the difference between JOIN and APPLY (CROSS APPLY / OUTER APPLY)?**
- *Tests:* SQL Server / advanced.
- *Approach:* APPLY lets the right side be a correlated table-valued expression;
  useful for "top N per group" patterns where the right side depends on the left.

**Q41. How do you find the symmetric difference of two tables (rows in A not in B, union rows in B not in A)?**
- *Tests:* Set operations.
- *Approach:* `(SELECT * FROM A EXCEPT SELECT * FROM B) UNION (SELECT * FROM B EXCEPT SELECT * FROM A)`.

**Q42. Find users who have placed orders in both January 2024 and January 2025.**
- *Tests:* Set intersection.
- *Approach:* `INTERSECT`, or self-join on user_id with two date filters.

**Q43. When would you use FULL OUTER JOIN?**
- *Tests:* Practical use.
- *Approach:* Reconciling two systems — e.g., "show me records in CRM but not ERP
  and vice versa." With `COALESCE(a.id, b.id)` to merge keys.

**Q44. How would you merge a slowly changing dimension Type 2 table?**
- *Tests:* Data warehousing.
- *Approach:* Find the current row per key (`valid_to IS NULL` or `is_current =
  TRUE` flag), JOIN to the fact table on the surrogate key.

**Q45. Find duplicate emails in a Users table.**
- *Tests:* Classic.
- *Approach:* `SELECT email, COUNT(*) FROM Users GROUP BY email HAVING COUNT(*) > 1`.

### E. Data warehousing & modeling (Q46–Q55)

**Q46. Explain Star Schema vs Snowflake Schema.**
- *Tests:* Modeling fundamentals.
- *Approach:* Star = fact table in center, denormalized dim tables around it
  (one level). Snowflake = normalized dims split into sub-tables (multiple
  levels). Star = faster queries (fewer joins), Snowflake = less redundancy.

**Q47. What's the difference between a fact table and a dimension table?**
- *Tests:* DWH basics.
- *Approach:* Fact = measurements, events, transactions (sales, clicks, calls).
  Dimension = descriptive attributes (customer, product, date, location).

**Q48. Explain the Medallion architecture (Bronze / Silver / Gold).**
- *Tests:* Modern DWH (you used this in InsightFlow).
- *Approach:* Bronze = raw, append-only, schema-on-read. Silver = cleaned,
  deduplicated, conformed, joined. Gold = aggregated, business-level,
  KPI-ready. Each layer adds quality and reduces volume.

**Q49. What are Slowly Changing Dimensions (SCD) Type 1, 2, 3?**
- *Tests:* Classic DW question.
- *Approach:* Type 1 = overwrite (no history). Type 2 = new row with effective
  dates / is_current flag (full history). Type 3 = new column for previous value
  (limited history).

**Q50. What's a surrogate key vs a natural key?**
- *Tests:* Key design.
- *Approach:* Natural = business-meaningful (SSN, email). Surrogate = synthetic
  integer, DB-generated, used in fact tables for stability across source changes.

**Q51. What is a factless fact table?**
- *Tests:* Niche DW.
- *Approach:* Records an event with no measurement (e.g., student attended class
  on a date). Used for coverage analysis and "didn't happen" reporting.

**Q52. How do you handle late-arriving facts in a star schema?**
- *Tests:* Real-world DWH.
- *Approach:* Accept the row with a back-dated event date; rebuild affected
  aggregates; flag in the audit log; downstream fact tables use the event date
  for partitioning, not the load date.

**Q53. What's a junk dimension?**
- *Tests:* Modeling depth.
- *Approach:* A dimension that holds low-cardinality flags and indicators
  (e.g., "is_promo", "is_gift", "is_return") that don't deserve their own dim.

**Q54. Explain a bridge table for many-to-many relationships.**
- *Tests:* Modeling depth.
- *Approach:* A fact table that resolves M:M (e.g., a customer can belong to
  multiple segments). Includes a weight column if distribution matters.

**Q55. What's the difference between a transactional fact table and a periodic snapshot?**
- *Tests:* Fact table types.
- *Approach:* Transactional = one row per event (order placed, ticket closed).
  Periodic snapshot = one row per entity per time period (account balance at
  end of each month). Accumulating snapshot = one row per process with
  start/end timestamps updated as it progresses.

### F. Performance & debugging (Q56–Q70)

**Q56. How do you find the slowest query in production?**
- *Tests:* Operational SQL.
- *Approach:* Query store (SQL Server), `pg_stat_statements` (Postgres),
  `INFORMATION_SCHEMA.PROCESSLIST` (MySQL), BigQuery `INFORMATION_SCHEMA.JOBS`,
  Snowflake `QUERY_HISTORY`. Look at duration, bytes scanned, rows scanned.

**Q57. What does EXPLAIN / EXPLAIN ANALYZE do?**
- *Tests:* Query optimization.
- *Approach:* Shows the query plan. Look for: Seq Scan on huge tables (need
  index), Nested Loop on large inputs (consider Hash Join), bad row estimates
  (stale stats), Sort on disk (memory issue).

**Q58. When does an index hurt performance?**
- *Tests:* Indexing trade-offs.
- *Approach:* Writes get slower (every INSERT/UPDATE/DELETE updates the index).
  Indexes on low-cardinality columns (boolean) often unused. Too many indexes
  bloat storage and slow planning.

**Q59. Clustered vs non-clustered index?**
- *Tests:* Indexing depth.
- *Approach:* Clustered = data is physically stored in index order (one per
  table, usually PK). Non-clustered = separate structure pointing to data rows
  (many per table).

**Q60. What's a covering index?**
- *Tests:* Advanced indexing.
- *Approach:* An index that includes all columns a query needs, so the DB
  doesn't have to go back to the table (no "bookmark lookup"). Speeds up
  read-heavy queries dramatically.

**Q61. How do you tune a query that's scanning 100M rows to return 10?**
- *Tests:* Optimization reasoning.
- *Approach:* Add a filter index, push predicates into subqueries early, replace
  `SELECT *` with only needed columns, partition the table, use materialized
  view for the aggregates.

**Q62. What is a materialized view? When to use one?**
- *Tests:* DW optimization.
- *Approach:* A pre-computed result of a query, stored on disk, periodically
  refreshed. Use for expensive aggregates run often; not for fresh-data queries.

**Q63. How would you handle NULL in a JOIN condition?**
- *Tests:* NULL semantics.
- *Approach:* `NULL = NULL` is false, so the join misses those rows. Use
  `COALESCE(a, 'default') = COALESCE(b, 'default')` or a separate IS NULL
  branch. Be explicit about intent.

**Q64. What's the difference between WHERE and ON in a LEFT JOIN?**
- *Tests:* Classic trick question.
- *Approach:* WHERE filters **after** the join (can convert LEFT to INNER if
  you filter on the right table). ON filters **during** the join (preserves
  LEFT semantics, fills NULLs on the right).

**Q65. How do you detect and remove duplicate rows?**
- *Tests:* Data cleaning in SQL.
- *Approach:* `ROW_NUMBER() OVER (PARTITION BY cols ORDER BY updated_at DESC) AS
  rn` then delete where rn > 1. Or insert into a temp table with DISTINCT and
  truncate+reload.

**Q66. What's a recursive CTE? Give a use case.**
- *Tests:* Advanced SQL.
- *Approach:* CTE that references itself. Use cases: org chart (manager →
  reports → reports), bill of materials, route finding, generating date spines.

**Q67. How do you generate a date spine in pure SQL?**
- *Tests:* Real analytics trick.
- *Approach:* Recursive CTE starting from a date, adding 1 day until end date.
  Or use `GENERATE_SERIES` (Postgres / Redshift / BigQuery).

**Q68. What's the difference between INTERSECT and INNER JOIN?**
- *Tests:* Set vs relational.
- *Approach:* INTERSECT operates on whole rows (set semantics, removes
  duplicates). INNER JOIN produces a cross-product with column-level
  relationships, no dedup.

**Q69. How do you handle timezone-aware timestamps?**
- *Tests:* Real-world data engineering.
- *Approach:* Always store in UTC. Convert to user TZ only at presentation.
  Use `TIMESTAMPTZ` in Postgres, `DATETIME` in BigQuery with timezone awareness.

**Q70. If a dashboard is loading slow, what's your debugging flow?**
- *Tests:* Operational thinking.
- *Approach:* (1) Look at the dashboard's underlying queries. (2) Check the
  query plan. (3) Check data growth — is the table now 10x larger? (4) Check
  index/partition health. (5) Add/refresh aggregations. (6) Cache or pre-aggregate
  if real-time freshness isn't needed.

---

## 2. Python core — 45 questions

### A. Data structures (Q71–Q80)

**Q71. Explain the difference between a list, tuple, set, and dict. When do you use each?**
- *Tests:* Foundational fluency.
- *Approach:* List = ordered, mutable, allows dupes, indexed by position. Tuple =
  ordered, immutable, hashable (can be a dict key). Set = unordered, no dupes,
  O(1) membership test. Dict = key→value mapping, O(1) lookup by key. Use the
  one matching the operations you need.

**Q72. Are strings mutable in Python? Why does `s = "hello"; s[0] = "H"` fail?**
- *Tests:* Immutability understanding.
- *Approach:* Strings are immutable. Any "modification" creates a new string. This
  is why string concat in a loop is slow — use `"".join()` instead.

**Q73. What's the difference between `==` and `is`?**
- *Tests:* Equality vs identity.
- *Approach:* `==` checks value equality (`[1,2] == [1,2]` is True). `is` checks
  identity (same object in memory). Use `is` for `None`, `True`, `False` (singleton).

**Q74. What is a Python decorator? Write one.**
- *Tests:* Intermediate Python.
- *Approach:* A function that takes a function and returns a wrapped function.
  Used for logging, timing, retry, auth. `@wraps(func)` preserves metadata.
  Real-world: `@app.get("/")` in FastAPI, `@dataclass` is class-level.

**Q75. What are `*args` and `**kwargs`?**
- *Tests:* Function signatures.
- *Approach:* `*args` = variable positional (tuple). `**kwargs` = variable keyword
  (dict). Order: regular → `*args` → keyword-only → `**kwargs`.

**Q76. Explain list/dict/set comprehensions. When NOT to use them?**
- *Tests:* Idiomatic Python.
- *Approach:* Concise loops. Avoid when the logic is complex (use a regular loop
  for readability) or when you need side effects (comprehensions should be
  pure expressions).

**Q77. What's a generator? Why use one?**
- *Tests:* Memory / streaming.
- *Approach:* Function with `yield` instead of `return`. Lazy evaluation — values
  produced on demand. Use for huge sequences (file lines, DB rows) where you
  can't fit everything in memory.

**Q78. Explain shallow copy vs deep copy.**
- *Tests:* Reference semantics.
- *Approach:* `b = a` is alias (same object). `b = a.copy()` or `list(a)` /
  `a[:]` is shallow (new outer container, same inner objects). `import copy;
  b = copy.deepcopy(a)` is deep (recursively new).

**Q79. What is the difference between `append` and `extend` for lists?**
- *Tests:* Basic list API.
- *Approach:* `append(x)` adds `x` as one element. `extend(iter)` adds each
  element. `[1,2].append([3,4])` → `[1,2,[3,4]]`. `[1,2].extend([3,4])` →
  `[1,2,3,4]`.

**Q80. How would you flatten a nested list?**
- *Tests:* Practical manipulation.
- *Approach:* `[item for sub in lst for item in sub]` for 2 levels. Recursive for
  arbitrary depth. `itertools.chain.from_iterable` for clean flat.

### B. Functions, OOP, and control flow (Q81–Q90)

**Q81. What is a lambda? When would you use one vs a def?**
- *Tests:* Functional Python.
- *Approach:* Anonymous one-line function. Use for short callbacks (`sorted(items,
  key=lambda x: x[1])`). Use `def` for anything more complex — lambdas hurt
  readability fast.

**Q82. Explain `map`, `filter`, `reduce`. Are they better than list comprehensions?**
- *Tests:* Functional style.
- *Approach:* `map(f, iter)` applies f to each. `filter(pred, iter)` keeps truthy.
  `reduce(f, iter)` accumulates. Comprehensions are usually clearer in Python
  and are the idiomatic choice.

**Q83. What is a context manager? How do you write one?**
- *Tests:* Resource management.
- *Approach:* `with` block that sets up and tears down. `__enter__` and
  `__exit__` methods, or `@contextmanager` decorator with `yield`. Files,
  DB connections, locks.

**Q84. What's the difference between an instance method, classmethod, and staticmethod?**
- *Tests:* OOP depth.
- *Approach:* Instance = takes `self`, accesses instance state. Classmethod =
  takes `cls`, used for alternative constructors. Staticmethod = no implicit
  arg, just a function namespaced in the class.

**Q85. What is `self`?**
- *Tests:* OOP basics.
- *Approach:* Reference to the current instance, passed implicitly as first
  argument. Convention only — you could name it `this` and it'd work, but don't.

**Q86. What is MRO (Method Resolution Order) in Python inheritance?**
- *Tests:* OOP depth.
- *Approach:* The order Python searches for a method in a class hierarchy with
  multiple inheritance. C3 linearization. Viewable via `Class.__mro__`.

**Q87. What are dunder (magic) methods? Give 3 examples.**
- *Tests:* Pythonic OOP.
- *Approach:* `__init__`, `__repr__`, `__str__`, `__len__`, `__getitem__`,
  `__iter__`, `__eq__`, `__hash__`, `__enter__`/`__exit__`, `__add__`. Let your
  objects work with built-in syntax.

**Q88. Explain `try / except / else / finally`.**
- *Tests:* Error handling.
- *Approach:* `try` = code that might raise. `except` = handle. `else` = runs only
  if no exception. `finally` = always runs (cleanup). Be specific in except
  clauses — never bare `except:`.

**Q89. What's the difference between `raise` and `raise from`?**
- *Tests:* Exception chaining.
- *Approach:* `raise NewError("...") from original_error` preserves the
  cause chain (`__cause__`). `raise NewError("...") from None` suppresses the
  chain. Default `raise` inside an `except` keeps the chain via `__context__`.

**Q90. What are type hints? Why use them?**
- *Tests:* Modern Python.
- *Approach:* `def f(x: int) -> str:`. They don't enforce at runtime (use
  `mypy` / `pyright` for that). They document intent, help IDEs autocomplete,
  and catch a class of bugs in CI.

### C. Memory, performance, and idioms (Q91–Q100)

**Q91. How are integers and strings stored in Python? Why is Python "slow"?**
- *Tests:* Mental model.
- *Approach:* Everything is an object on the heap. Integers are full Python
  objects, not fixed-width C ints. Garbage-collected. Loops interpret bytecode
  per iteration. C/Numpy is ~100x faster for numeric work.

**Q92. What's the GIL? Why does it exist? Does it matter for data work?**
- *Tests:* Concurrency.
- *Approach:* Global Interpreter Lock — only one Python bytecode thread runs at a
  time, even on multi-core. Simplifies memory management. It matters for
  CPU-bound work (use `multiprocessing` instead of `threading`). For I/O-bound
  work (DB calls, HTTP), threads are fine because they release the GIL during
  I/O.

**Q93. When do you use `multiprocessing` vs `threading` vs `asyncio`?**
- *Tests:* Concurrency fluency.
- *Approach:* Threading = I/O-bound, shared state, simpler. Multiprocessing =
  CPU-bound, sidesteps GIL, more memory. Asyncio = many I/O-bound tasks
  efficiently (thousands of HTTP calls), single thread, cooperative.

**Q94. Explain `__slots__`. Why use it?**
- *Tests:* Memory optimization.
- *Approach:* Class-level declaration of allowed attributes. Removes the
  per-instance `__dict__`, saves memory (10–50% for small objects). Trade-off:
  no dynamic attribute assignment.

**Q95. How do you profile slow Python code?**
- *Tests:* Performance debugging.
- *Approach:* `cProfile` + `pstats` for function-level. `line_profiler` for
  line-level. `memory_profiler` for memory. `timeit` for micro-benchmarks.
  Always profile before optimizing.

**Q96. What's the difference between an iterator and an iterable?**
- *Tests:* Iteration protocol.
- *Approach:* Iterable = has `__iter__` returning an iterator. Iterator = has
  `__next__` and `__iter__` (returns self). All iterators are iterables, not
  vice versa. Lists are iterables; `iter(list)` returns an iterator.

**Q97. Explain `*` unpacking.**
- *Tests:* Idiomatic Python.
- *Approach:* `a, *rest, b = [1,2,3,4,5]` → `a=1, rest=[2,3,4], b=5`. Works in
  function calls: `f(*args, **kwargs)`. In dict literals:
  `{**defaults, **overrides}`.

**Q98. How do you merge two dicts in Python 3.9+?**
- *Tests:* Modern syntax.
- *Approach:* `merged = a | b` (PEP 584). Or `{**a, **b}`. In-place: `a |= b`.

**Q99. What is the walrus operator `:=`? When is it useful?**
- *Tests:* Modern Python (3.8+).
- *Approach:* Assignment expression. Lets you assign and use a value in the same
  expression. `if (n := len(items)) > 10:`. Useful in comprehensions to avoid
  recomputing.

**Q100. How do you handle large JSON files in Python?**
- *Tests:* Real data engineering.
- *Approach:* For huge files: `ijson` for streaming parse, or load line-by-line
  (JSONL). For moderately large: `pandas.read_json(lines=True)` or `orjson`
  (10x faster than stdlib).

### D. Testing, packaging, and tooling (Q101–Q115)

**Q101. What is `pytest`? How is it different from `unittest`?**
- *Tests:* Testing fluency.
- *Approach:* `pytest` is a third-party framework. Less boilerplate (no class
  needed), powerful fixtures, parametrization, rich plugin ecosystem
  (`pytest-cov`, `pytest-mock`). `unittest` is stdlib, xUnit-style.

**Q102. What is mocking? When do you use it?**
- *Tests:* Testing.
- *Approach:* Replace a real dependency (API call, DB) with a fake that records
  calls and returns canned responses. `unittest.mock`. Use for unit tests; for
  integration tests, use the real thing.

**Q103. How do you structure a Python project?**
- *Tests:* Code organization.
- *Approach:* `src/` layout: `src/myapp/` with modules, `tests/` mirroring
  source, `pyproject.toml` or `setup.py`, `README.md`, `requirements.txt` or
  `poetry.lock`. Entry point declared in `pyproject.toml`.

**Q104. What is a virtual environment and why use one?**
- *Tests:* Foundational.
- *Approach:* Isolated Python interpreter + site-packages per project. `python -m
  venv .venv`. Avoids global package conflicts, makes `requirements.txt`
  reproducible.

**Q105. `pip` vs `poetry` vs `conda` vs `uv`?**
- *Tests:* Tooling.
- *Approach:* pip = baseline installer. venv + pip is the simplest. poetry = pip
  + venv + dependency resolver + packaging. conda = pip + non-Python deps
  (common in DS for BLAS, CUDA). uv = Rust-based, much faster pip replacement.

**Q106. What is a `pyproject.toml`?**
- *Tests:* Modern packaging.
- *Approach:* PEP 621 standardized config. Replaces setup.py, setup.cfg, etc. Holds
  build system, dependencies, tool configs (ruff, mypy, pytest).

**Q107. What is `__init__.py` for? When would you leave it empty?**
- *Tests:* Packages.
- *Approach:* Marks a directory as a package. Empty = use default behavior.
  Non-empty = expose specific things (`from .module import X` to flatten the API).

**Q108. How do you log in production Python?**
- *Tests:* Observability.
- *Approach:* `logging` module, not `print`. Configure via `dictConfig`. Use
  structured logs (JSON). Send to stdout in containerized apps (let the
  orchestrator collect). Libraries should never configure root logger.

**Q109. How would you make a Python script run faster?**
- *Tests:* Performance mindset.
- *Approach:* Profile first. Then: vectorize with NumPy/pandas, use Cython/Numba
  for hot loops, cache with `functools.lru_cache`, parallelize CPU work with
  `multiprocessing`, batch I/O, push work to the database (SQL > Python for
  most transformations).

**Q110. How do you handle secrets in Python?**
- *Tests:* Security.
- *Approach:* Never commit. Use environment variables (`.env` + `python-dotenv`).
  Cloud secret managers (AWS Secrets Manager, Vault) in production. Never
  print or log them. Sanitize logs with regex (`sk-ant-...`).

**Q111. What is a dataclass? Why prefer it over a regular class?**
- *Tests:* Modern Python.
- *Approach:* `@dataclass` auto-generates `__init__`, `__repr__`, `__eq__`. Less
  boilerplate. `frozen=True` makes it immutable (hashable, dict-keyable).

**Q112. How do you make an HTTP request in Python?**
- *Tests:* I/O.
- *Approach:* `requests` (synchronous, simple). For async: `httpx` or `aiohttp`.
  Always set timeouts, handle status codes, retry with exponential backoff.

**Q113. What's the difference between `pip install` and `pip install -e`?**
- *Tests:* Packaging.
- *Approach:* Regular install copies into site-packages. `-e` (editable) installs
  a symlink to your source — code changes are immediately effective, used in
  development.

**Q114. How do you read a 10GB CSV without crashing?**
- *Tests:* Real data engineering.
- *Approach:* `pd.read_csv(..., chunksize=100_000)` and process per chunk, or use
  Dask / Polars (lazy, out-of-core). Convert to Parquet first if you'll read
  repeatedly (10x smaller + columnar).

**Q115. Explain exception hierarchies. When do you create a custom exception?**
- *Tests:* Defensive design.
- *Approach:* All exceptions inherit from `BaseException` (but use `Exception`).
  Create custom ones when callers need to catch a specific failure mode
  distinctly from generic `ValueError`. Keep them in a single `errors.py`.

---

## 3. Pandas & NumPy — 35 questions

### A. Loading & inspecting (Q116–Q120)

**Q116. How do you read a CSV that's 5GB?**
- *Tests:* Memory awareness.
- *Approach:* `pd.read_csv(path, chunksize=500_000)`, process per chunk, concat at
  end. Or convert to Parquet once. Or use Dask/Polars.

**Q117. How do you read only specific columns from a large CSV?**
- *Tests:* Column selection.
- *Approach:* `pd.read_csv(path, usecols=['col1', 'col2'])`. Big speed/memory
  win.

**Q118. How do you set dtypes on read to save memory?**
- *Tests:* Optimization.
- *Approach:* `dtype={'col': 'int32', 'cat_col': 'category'}`. Categoricals save
  massive memory for string columns with low cardinality. Downcast int/float
  with `pd.to_numeric(..., downcast='integer')`.

**Q119. How do you get summary stats of a DataFrame?**
- *Tests:* Inspection.
- *Approach:* `df.info()`, `df.describe(include='all')`, `df.head()`, `df.dtypes`,
  `df.isna().sum()` for null counts.

**Q120. What's the difference between `.iloc` and `.loc`?**
- *Tests:* Selection.
- *Approach:* `.loc` = label-based (inclusive on both ends). `.iloc` =
  integer-position-based (exclusive on the end, like Python slicing).

### B. Transformation (Q121–Q130)

**Q121. `df.merge` vs `df.join` vs `pd.concat`?**
- *Tests:* Combine.
- *Approach:* `merge` = SQL-style joins on column(s). `join` = join on index by
  default. `concat` = stack horizontally (axis=1) or vertically (axis=0).

**Q122. How do you melt a wide table to long?**
- *Tests:* Reshape.
- *Approach:* `pd.melt(df, id_vars=['id'], var_name='metric', value_name='value')`.

**Q123. How do you pivot long to wide?**
- *Tests:* Reshape.
- *Approach:* `df.pivot(index='id', columns='metric', values='value')`. Use
  `pivot_table` with `aggfunc` if there are duplicates.

**Q124. How do you handle missing values?**
- *Tests:* Cleaning.
- *Approach:* `df.isna()`, `df.fillna(value)`, `df.dropna()`. For time series,
  `df.interpolate()` or forward fill. Never silently fill — think about why
  it's missing (MCAR, MAR, MNAR).

**Q125. What's the difference between `apply`, `map`, `applymap`, `transform`, `agg`?**
- *Tests:* Method confusion.
- *Approach:* `map` = Series only, elementwise. `apply` = Series elementwise or
  DataFrame columnwise/rowwise. `applymap` = DataFrame elementwise (deprecated,
  use `df.map`). `transform` = like apply but must return same shape. `agg` =
  one or many aggregations after groupby.

**Q126. Explain `groupby().agg()` and `groupby().transform()`.**
- *Tests:* Aggregation.
- *Approach:* `agg` returns one row per group. `transform` returns same shape as
  input (e.g., group mean broadcast back to each row — useful for
  group-level normalization).

**Q127. How do you compute a cumulative metric per group?**
- *Tests:* Window-like ops.
- *Approach:* `df.groupby('user')['amount'].cumsum()`. For more complex windows
  (rolling, expanding), use `.rolling().sum()` or `.expanding().mean()`.

**Q128. How do you find the top N rows per group?**
- *Tests:* Common analytics.
- *Approach:* `df.sort_values('val', ascending=False).groupby('g').head(3)`.
  Or `df.groupby('g').apply(lambda x: x.nlargest(3, 'val'))`.

**Q129. What's a MultiIndex? When is it useful?**
- *Tests:* Indexing depth.
- *Approach:* Hierarchical index (row or column). `df.set_index(['a','b'])`.
  Powerful for reshape (stack/unstack) and groupby. Can be confusing — flatten
  early if you're not sure you need it.

**Q130. How do you vectorize a custom Python function over a DataFrame?**
- *Tests:* Performance.
- *Approach:* Prefer pandas/numpy built-ins first. If must use custom: `np.vectorize`
  is a thin wrapper (not actually faster). Real speedup: `df['col'].map(dict)`,
  `df['col'].str.contains(pattern)`, Numba's `@jit`, or rewrite in SQL.

### C. Time series & strings (Q131–Q138)

**Q131. How do you convert a string column to datetime?**
- *Tests:* Time series.
- *Approach:* `pd.to_datetime(df['date_str'], format='%Y-%m-%d')`. For mixed
  formats, omit `format` and let pandas infer (slower but flexible). Set
  `errors='coerce'` to make invalid → NaT.

**Q132. How do you resample time series data?**
- *Tests:* Time series.
- *Approach:* `df.set_index('date').resample('D').sum()` for daily from hourly.
  'D', 'W', 'M', 'Q', 'Y'. Use `.agg()` for multiple stats at once.

**Q133. How do you compute a 7-day rolling average?**
- *Tests:* Time series.
- *Approach:* `df.rolling(window=7).mean()`. Or `df.rolling(7, min_periods=1).mean()`
  to allow shorter windows at the start.

**Q134. How do you extract year/month/day from a datetime column?**
- *Tests:* Feature engineering.
- *Approach:* `df['date'].dt.year`, `.dt.month`, `.dt.day`, `.dt.dayofweek`,
  `.dt.hour`, `.dt.is_month_end`, etc.

**Q135. How do you filter rows by a date range?**
- *Tests:* Time filtering.
- *Approach:* `df[(df['date'] >= '2024-01-01') & (df['date'] < '2024-02-01')]`. Or
  with a DatetimeIndex, `df.loc['2024-01']`.

**Q136. How do you handle timezone-aware timestamps?**
- *Tests:* Real data.
- *Approach:* `df['date'].dt.tz_localize('UTC')` to add, `dt.tz_convert('US/Pacific')`
  to change. Always store in UTC; convert only at the edge.

**Q137. How do you extract substrings or match patterns?**
- *Tests:* String methods.
- *Approach:* `df['col'].str.extract(r'(\d+)')`, `.str.contains('pattern')`,
  `.str.replace('a', 'b', regex=True)`, `.str.split(',')`, `.str.len()`.

**Q138. How do you count word frequencies across a text column?**
- *Tests:* Text analytics.
- *Approach:* `df['text'].str.split().explode().value_counts()`. For n-grams,
  pre-tokenize. For top-k per row, `df['text'].str.findall(r'\w+').apply(Counter)`.

### D. Performance & best practices (Q139–Q150)

**Q139. What's the difference between NumPy arrays and Pandas Series?**
- *Tests:* Foundations.
- *Approach:* NumPy = homogeneous multidimensional array, fast, low-level. Pandas
  Series = labeled 1D array with index, supports heterogeneous data (per
  column) and missing values. DataFrame = column-wise collection of Series.

**Q140. What is broadcasting in NumPy?**
- *Tests:* Vectorization.
- *Approach:* NumPy auto-aligns arrays of different shapes for arithmetic if
  dimensions are compatible. `np.array([1,2,3]) + 5` works because 5 is
  broadcast to `[5,5,5]`. Saves loops, much faster.

**Q141. How do you avoid the `SettingWithCopyWarning`?**
- *Tests:* Pandas gotcha.
- *Approach:* Use `.loc[row_mask, 'col'] = value` for assignment, never chained
  indexing like `df[df['a']>0]['b'] = 1` (operates on a copy). When in doubt,
  `.copy()` explicitly.

**Q142. How do you chain methods in pandas without it breaking?**
- *Tests:* Style + correctness.
- *Approach:* Use `.pipe()` for functions. For pure pandas, the assignment
  pattern is fine: `df = (df.query('x > 0').assign(y=lambda d: d.x*2).groupby('g').sum())`.

**Q143. How do you speed up a slow groupby?**
- *Tests:* Performance.
- *Approach:* Pre-sort (not always), use categorical for the group key, avoid
  custom apply (vectorize), use `agg` with multiple funcs in one pass, switch
  to Polars/Dask for very large data.

**Q144. Why is my merge producing duplicate rows?**
- *Tests:* Debugging.
- *Approach:* Either (a) duplicate keys on one or both sides — check with
  `.duplicated().sum()`, or (b) one-to-many relationship that you didn't
  expect. Use `validate='one_to_one'` or `validate='1:m'` to catch this at
  merge time.

**Q145. How do you check if two DataFrames are equal?**
- *Tests:* Testing.
- *Approach:* `df.equals(other)` or `(df == other).all().all()` for values
  only. For tolerance on floats, `np.allclose(df, other)`. For schema too,
  check dtypes and shape.

**Q146. What does `inplace=True` do? Should you use it?**
- *Tests:* Method option.
- *Approach:* Modifies the object instead of returning a new one. Modern
  pandas discourages it — confusing in method chains, and a copy is
  unavoidable internally anyway. Prefer reassignment.

**Q147. How do you explode a list column?**
- *Tests:* Reshape.
- *Approach:* `df.explode('list_col')`. Each list element becomes its own row;
  other columns are duplicated. Reverse with `groupby + agg(list)`.

**Q148. What's a categorical dtype and when should you use it?**
- *Tests:* Memory.
- *Approach:* For string columns with low cardinality (≤ 50 unique values,
  thousands of rows). Internally stored as int codes + a categories table.
  Saves 5–10x memory, faster groupby/merge.

**Q149. How do you handle a column with mixed types?**
- *Tests:* Real data.
- *Approach:* Read with `dtype=str`, clean with `.str.strip()`, then
  `pd.to_numeric(errors='coerce')`. Or read with low_memory=False and inspect
  for warnings.

**Q150. When would you use Polars or Dask instead of Pandas?**
- *Tests:* Tool selection.
- *Approach:* Polars = Rust-based, lazy query optimizer, 5–10x faster, stricter
  API. Use for new projects on 1M+ row data. Dask = parallel pandas, scales
  to clusters. Use when you have existing pandas code and need to scale out.

---

## 4. Statistics & Probability — 40 questions

### A. Descriptive (Q151–Q160)

**Q151. What's the difference between mean, median, and mode? When is each useful?**
- *Tests:* Basics.
- *Approach:* Mean = arithmetic average, sensitive to outliers. Median = middle
  value, robust. Mode = most frequent. Use median for skewed data (salary,
  house prices). Use mode for categorical.

**Q152. What is standard deviation? Variance?**
- *Tests:* Spread.
- *Approach:* Variance = avg squared deviation from mean. Std = sqrt of variance,
  in original units. Low std = data clustered; high std = spread out.

**Q153. What are the 5-number summary?**
- *Tests:* Distribution literacy.
- *Approach:* Min, Q1 (25th percentile), Median (Q2), Q3 (75th), Max. Basis of
  the boxplot. IQR = Q3 − Q1, robust spread.

**Q154. What is a percentile? What's the IQR?**
- *Tests:* Quantiles.
- *Approach:* p-th percentile = value below which p% of data lies. IQR = Q3 − Q1,
  middle 50% spread. Outlier rule: < Q1 − 1.5*IQR or > Q3 + 1.5*IQR.

**Q155. What is a z-score?**
- *Tests:* Normalization.
- *Approach:* z = (x − mean) / std. Tells you how many std away from mean. Useful
  for anomaly detection (|z| > 3 is common threshold).

**Q156. Explain skewness and kurtosis.**
- *Tests:* Distribution shape.
- *Approach:* Skewness = asymmetry. Right-skewed (positive) = long tail right
  (income). Left-skewed = long tail left. Kurtosis = tail heaviness vs normal
  distribution. High kurtosis = more outliers.

**Q157. What is covariance vs correlation?**
- *Tests:* Relationship.
- *Approach:* Covariance = unscaled joint variability (units = x*y). Correlation
  = covariance normalized to [-1, 1] (Pearson). Correlation = 0 means
  uncorrelated, NOT independent (could be non-linear).

**Q158. What is the difference between population and sample statistics?**
- *Tests:* Inference.
- *Approach:* Population = entire group you care about. Sample = subset you
  actually measure. Population parameters (μ, σ) vs sample statistics (x̄, s).
  In practice you almost always have samples.

**Q159. What is the law of large numbers?**
- *Tests:* Limits.
- *Approach:* As sample size → ∞, the sample mean converges to the true mean.
  Intuition: more rolls of a fair die → average closer to 3.5.

**Q160. What is the Central Limit Theorem (CLT)? Why does it matter?**
- *Tests:* Most important stat concept.
- *Approach:* The mean of many independent samples (regardless of original
  distribution) is approximately normal, with mean = population mean and std =
  population std / sqrt(n). Why we can do t-tests and confidence intervals on
  almost anything. n ≥ 30 is a rough rule of thumb.

### B. Probability (Q161–Q170)

**Q161. What is the difference between independent and mutually exclusive events?**
- *Tests:* Probability fundamentals.
- *Approach:* Mutually exclusive (disjoint) = can't both happen (roll a 2 and a
  3 on one die). Independent = one doesn't affect the other (flipping heads
  twice). Two mutually exclusive events with non-zero probability are NOT
  independent.

**Q162. Explain Bayes' theorem with an example.**
- *Tests:* Bayesian reasoning.
- *Approach:* P(A|B) = P(B|A) * P(A) / P(B). Classic example: medical test.
  P(disease|positive test) is much lower than P(positive|disease) if disease
  is rare. Always condition on the prior.

**Q163. What is a PDF vs CDF?**
- *Tests:* Continuous distributions.
- *Approach:* PDF = probability density at x (area under curve over interval =
  probability). CDF = P(X ≤ x), monotonically non-decreasing from 0 to 1.

**Q164. What is the difference between discrete and continuous probability distributions? Give examples.**
- *Tests:* Distribution types.
- *Approach:* Discrete = countable outcomes (Bernoulli, Binomial, Poisson,
  Geometric). Continuous = uncountable (Normal, Uniform, Exponential, Beta).
  Pick based on what your data represents.

**Q165. What is a normal distribution? Why is it so common?**
- *Tests:* Most-used distribution.
- *Approach:* Bell curve, symmetric, defined by mean and std. 68-95-99.7 rule.
  Common because of CLT — many natural phenomena are sums of small independent
  effects. Caveat: financial returns are NOT normal (fat tails).

**Q166. What is a long-tail distribution?**
- *Tests:* Real-world data.
- *Approach:* Most observations are small, a few are huge (city populations,
  word frequencies, music streams, income). NOT normal — has a heavy right
  tail. Use log scale, or model with Pareto / lognormal.

**Q167. Explain the Monty Hall problem.**
- *Tests:* Counter-intuitive probability.
- *Approach:* 3 doors, 1 car. You pick one. Host opens a different door showing
  a goat. Should you switch? YES — switching wins 2/3, staying wins 1/3. The
  host's action gives you information.

**Q168. What is expected value?**
- *Tests:* Decision math.
- *Approach:* E[X] = sum of x * P(x). The "average" outcome over many trials.
  Used in A/B testing, betting, expected cost calculations.

**Q169. What is the difference between a frequentist and Bayesian view of probability?**
- *Tests:* Statistical philosophy.
- *Approach:* Frequentist = probability is long-run frequency (p-value is
  behavior under repeated sampling). Bayesian = probability is degree of
  belief, updated with evidence (posterior = prior * likelihood). Bayesian
  gives credible intervals, frequentist gives confidence intervals.

**Q170. What's a prior and posterior?**
- *Tests:* Bayesian depth.
- *Approach:* Prior = belief before seeing data. Likelihood = P(data | params).
  Posterior = belief after seeing data = prior * likelihood / evidence. Posterior
  shrinks toward prior when data is weak.

### C. Hypothesis testing & A/B (Q171–Q185)

**Q171. What is a p-value? Common misinterpretations.**
- *Tests:* Most-asked stats question.
- *Approach:* p = P(data this extreme or more | null is true). NOT "probability
  the null is true" or "probability you made a mistake." A small p rejects the
  null; it does not prove the alternative.

**Q172. What are Type I and Type II errors?**
- *Tests:* Test errors.
- *Approach:* Type I = false positive (reject true null). Type II = false negative
  (fail to reject false null). α = P(Type I), β = P(Type II). Power = 1 − β.

**Q173. When would you use a t-test vs z-test vs chi-square vs ANOVA?**
- *Tests:* Test selection.
- *Approach:* t-test = compare means, small sample, unknown population std. z-test
  = compare means, large sample or known std. chi-square = categorical
  association (contingency table) or goodness of fit. ANOVA = compare 3+ group
  means.

**Q174. How do you calculate the required sample size for an A/B test?**
- *Tests:* Experimental design.
- *Approach:* Inputs: baseline rate, minimum detectable effect (MDE), α
  (usually 0.05), power (usually 0.8). Formula uses z-scores. Use
  `statsmodels.stats.proportion.proportion_effectsize` + `NormalIndPower` or
  Evan Miller's calculator.

**Q175. What is statistical power?**
- *Tests:* Experimental design.
- *Approach:* P(detect a real effect | effect exists) = 1 − β. Depends on
  effect size, sample size, α, and variance. Higher power needs more samples
  or larger effects.

**Q176. What is a confidence interval? Is a 95% CI the probability the true value is in it?**
- *Tests:* CI interpretation.
- *Approach:* No — that's the Bayesian interpretation. Frequentist: if you
  repeated the experiment many times, 95% of the CIs would contain the true
  value. For a given CI, the true value is either in it or not.

**Q177. How do you handle multiple comparisons?**
- *Tests:* Multiple testing.
- *Approach:* More tests = more false positives by chance. Bonferroni: divide α
  by number of tests. FDR (Benjamini-Hochberg): control expected proportion of
  false discoveries. For many metrics, prefer FDR.

**Q178. What is a p-hacking problem? How do you avoid it?**
- *Tests:* Experimental integrity.
- *Approach:* Stopping tests when p < 0.05, slicing segments until something
  works, trying many metrics. Fix: pre-register the analysis plan, use
  sequential testing, or adjust for multiple comparisons.

**Q179. Explain the Bonferroni correction.**
- *Tests:* Multiple testing.
- *Approach:* Multiply each p-value by the number of tests, or equivalently
  require p < α/k. Conservative — controls FWER. Use FDR for more power.

**Q180. How do you test if a metric change is significant?**
- *Tests:* Real-world.
- *Approach:* State null and alternative. Choose test (proportion z-test for
  conversion rate, t-test for continuous metric, chi-square for categorical).
  Compute test statistic, p-value, and effect size. Report all three — p
  without effect size is incomplete.

**Q181. What is a one-tailed vs two-tailed test? When to use which?**
- *Tests:* Direction of effect.
- *Approach:* Two-tailed = effect could go either way (almost always default).
  One-tailed = you have a strong prior on direction. Using one-tailed to "get
  significance" is a red flag.

**Q182. How would you design an A/B test for a new recommendation algorithm?**
- *Tests:* Experimental design.
- *Approach:* Define primary metric (CTR, watch time, conversion). Compute
  baseline + MDE → sample size. Randomize users (not sessions). Run for at
  least 1 business cycle (week). Use a holdout/AA test to validate the
  randomization. Check for SRM (sample ratio mismatch).

**Q183. What is SRM in A/B testing? How do you detect it?**
- *Tests:* Operational experimentation.
- *Approach:* Sample Ratio Mismatch — actual split differs from planned. Detect
  with chi-square goodness of fit on day 1. Causes: bot traffic, redirect
  bugs, time-of-day effects. Fix root cause, don't just adjust.

**Q184. What is sequential testing? When would you use it?**
- *Tests:* Modern experimentation.
- *Approach:* Allows peeking at results without inflating Type I error.
  Algorithms: mSPRT, always-valid CIs, group sequential. Use when monitoring
  metrics continuously (e.g., incident response).

**Q185. What is the difference between statistical significance and practical significance?**
- *Tests:* Judgment.
- *Approach:* Statistical = unlikely under null. Practical = large enough to
  matter for the business. With huge samples, tiny effects are "significant."
  Always report effect size and cost/benefit.

### D. Causal inference (Q186–Q190)

**Q186. What is the difference between correlation and causation?**
- *Tests:* Most common conceptual question.
- *Approach:* Correlation = variables move together. Causation = one causes the
  other. Confounders, reverse causation, coincidence. Correlation is necessary
  but not sufficient for causation.

**Q187. What is Simpson's paradox? Give an example.**
- *Tests:* Real-world reasoning.
- *Approach:* A trend appears in groups but reverses when groups are combined
  (or vice versa). Classic: treatment looks better overall but worse in every
  subgroup. Often due to a confounding variable.

**Q188. How do you estimate causal effects from observational data?**
- *Tests:* Advanced.
- *Approach:* Methods: difference-in-differences, propensity score matching,
  instrumental variables, regression discontinuity, synthetic control. Each
  has assumptions — know them.

**Q189. What is a confounder? An instrumental variable?**
- *Tests:* Causal depth.
- *Approach:* Confounder = variable that affects both treatment and outcome,
  creating spurious association. IV = variable that affects treatment but not
  outcome except through treatment, used to isolate causal effect.

**Q190. How would you evaluate if a feature is causing user churn?**
- *Tests:* Applied causal.
- *Approach:* Start with correlation (cohort analysis, retention curves by
  feature usage). Move to causal: A/B test removing the feature, or
  observational with propensity matching. Be honest about uncertainty.

---

## 5. Machine Learning fundamentals — 60 questions

### A. Core concepts (Q191–Q210)

**Q191. Supervised vs unsupervised vs reinforcement learning? Examples of each.**
- *Tests:* Basic taxonomy.
- *Approach:* Supervised = labeled data, predict y from X (regression,
  classification). Unsupervised = no labels, find structure (clustering,
  dimensionality reduction, anomaly detection). Reinforcement = agent learns
  from rewards in an environment (game playing, robotics).

**Q192. Regression vs classification?**
- *Tests:* Problem types.
- *Approach:* Regression = continuous output (price, count). Classification =
  categorical output (spam/not, which disease). Same algorithms can often do
  both (logistic regression, trees).

**Q193. What's the bias-variance tradeoff?**
- *Tests:* Fundamental.
- *Approach:* Bias = error from wrong assumptions (underfitting). Variance = error
  from sensitivity to training data (overfitting). Total error = bias² +
  variance + irreducible noise. Regularization increases bias, decreases
  variance. Need to find the sweet spot via CV.

**Q194. What is overfitting? How do you prevent it?**
- *Tests:* Most practical ML question.
- *Approach:* Model memorizes training data, fails on unseen. Fixes: more data,
  simpler model, regularization (L1/L2/dropout), early stopping, cross-validation,
  data augmentation, ensembling. Detect with held-out validation.

**Q195. What is underfitting?**
- *Tests:* Other end of the spectrum.
- *Approach:* Model too simple to capture the pattern. Symptoms: high training
  AND test error. Fix: more complex model, better features, less regularization.

**Q196. Explain the difference between L1 and L2 regularization.**
- *Tests:* Regularization.
- *Approach:* L1 (Lasso) = sum of |w|, drives some weights to 0, feature
  selection. L2 (Ridge) = sum of w², shrinks all weights, smoother. Elastic
  Net = combination.

**Q197. What is cross-validation? Why use it over a single train/test split?**
- *Tests:* Validation.
- *Approach:* K-fold CV: split data into k parts, train on k-1, validate on the
  held-out, rotate. Average across folds. Uses all data for both training and
  validation, more stable estimate of generalization. Stratified for
  classification.

**Q198. What's the difference between validation and test sets?**
- *Tests:* Discipline.
- *Approach:* Validation = used to tune hyperparameters and pick models. Test =
  used ONCE at the end to estimate final generalization. Touching the test set
  multiple times = data leakage, your "test" score is no longer honest.

**Q199. What is data leakage? Give 3 examples.**
- *Tests:* #1 killer of ML projects.
- *Approach:* Test info influencing training. Examples: (1) scaling using stats
  from full dataset including test; (2) target leak — feature derived from the
  target; (3) temporal leak — training on future to predict past; (4) duplicate
  rows in both train and test.

**Q200. What is feature engineering? Why is it more important than algorithm choice?**
- *Tests:* Practical.
- *Approach:* Creating/modifying features to help the model. Often the biggest
  lever (Andrew Ng: "the features are what matter"). Includes aggregations,
  ratios, datetime extraction, interactions, target encoding, text features.
  Domain knowledge is key.

**Q201. How do you handle categorical features?**
- *Tests:* Preprocessing.
- *Approach:* Low cardinality → one-hot. High cardinality → target encoding,
  frequency encoding, or learned embeddings. Trees can handle label-encoded
  ordinals; linear models need one-hot or target.

**Q202. What is target encoding? What are its risks?**
- *Tests:* Advanced preprocessing.
- *Approach:* Replace category with mean of target for that category. Risk:
  leakage (target used in feature). Mitigate with K-fold target encoding or
  smoothing toward global mean.

**Q203. How do you handle missing values?**
- *Tests:* Preprocessing.
- *Approach:* Three types: MCAR, MAR, MNAR. Strategies: drop rows/columns
  (last resort), impute (mean/median/mode for simple, KNN/Iterative for
  advanced), model-based imputation. For trees, XGBoost/LightGBM handle NaN
  natively.

**Q204. How do you handle imbalanced classes?**
- *Tests:* Real-world ML.
- *Approach:* Resampling: oversample minority (SMOTE, ADASYN), undersample
  majority. Class weights in loss (most libraries support). Threshold tuning.
  Use PR-AUC, not accuracy. For extreme imbalance, use anomaly detection
  framing.

**Q205. What is SMOTE? When to use it vs not?**
- *Tests:* Resampling.
- *Approach:* Synthetic Minority Over-sampling: creates new minority points by
  interpolating between neighbors. Use when you have enough data and a
  continuous feature space. Don't use with high-dim sparse data, and never
  generate samples for the test set.

**Q206. What's the curse of dimensionality?**
- *Tests:* Conceptual.
- *Approach:* As features grow, data becomes sparse in high-dim space, distance
  metrics become meaningless, models overfit. Mitigations: feature selection,
  PCA, regularized models, more data.

**Q207. What is dimensionality reduction? When to use PCA vs t-SNE vs UMAP?**
- *Tests:* DR methods.
- *Approach:* PCA = linear, preserves global variance, fast, good for
  preprocessing and feature engineering. t-SNE = non-linear, preserves local
  neighborhoods, for visualization only (don't use for features). UMAP = like
  t-SNE but faster and preserves more global structure, can be used for
  features.

**Q208. What are hyperparameters vs parameters?**
- *Tests:* Vocabulary.
- *Approach:* Parameters = learned from data (weights). Hyperparameters = set
  before training (learning rate, tree depth, regularization strength). Tune
  via grid/random/Bayesian search on validation set.

**Q209. Grid search vs random search vs Bayesian optimization?**
- *Tests:* Tuning.
- *Approach:* Grid = exhaustive over a grid, expensive. Random = sample N
  combinations, often as good as grid for fewer iterations. Bayesian
  (Optuna, Hyperopt) = model the validation surface, sample smartly. For deep
  learning, use population-based or Hyperband.

**Q210. What's a pipeline in scikit-learn? Why use it?**
- *Tests:* Best practice.
- *Approach:* `Pipeline([('scaler', StandardScaler()), ('clf', LogisticRegression())])`.
  Ensures preprocessing is fit only on training folds, prevents leakage, makes
  the workflow serializable. Use `ColumnTransformer` for heterogeneous columns.

### B. Evaluation metrics (Q211–Q225)

**Q211. What is accuracy? When is it misleading?**
- *Tests:* Foundational.
- *Approach:* (TP + TN) / total. Misleading on imbalanced data: 99% accuracy on
  a 99:1 dataset by predicting all majority.

**Q212. What is precision? Recall? F1?**
- *Tests:* Core metrics.
- *Approach:* Precision = TP / (TP + FP) = "of predicted positive, how many are
  right." Recall = TP / (TP + FN) = "of actual positive, how many caught."
  F1 = 2 * P * R / (P + R). Tradeoff: raising threshold increases P, decreases
  R.

**Q213. What is a confusion matrix?**
- *Tests:* Diagnostic tool.
- *Approach:* 2x2 table: rows = actual, cols = predicted. TP, FP, FN, TN cells.
  Diagonal = correct. For multiclass, NxN.

**Q214. What is ROC-AUC?**
- *Tests:* Threshold-free metric.
- *Approach:* Plots TPR vs FPR at all thresholds. AUC = probability the model
  ranks a random positive above a random negative. Threshold-free, good for
  comparing classifiers. Be careful with imbalanced data — PR-AUC is more
  informative.

**Q215. What is PR-AUC? When is it preferred over ROC-AUC?**
- *Tests:* Metric selection.
- *Approach:* Precision-Recall curve. Preferred for highly imbalanced data
  (rare disease, fraud). Not affected by large TN counts the way ROC is.

**Q216. What is log loss? Why use it?**
- *Tests:* Probabilistic metric.
- *Approach:* -mean(y*log(p) + (1-y)*log(1-p)). Penalizes confident wrong
  predictions heavily. Use when you care about calibration, not just ranking.

**Q217. What is MAE, MSE, RMSE, R² for regression?**
- *Tests:* Regression metrics.
- *Approach:* MAE = mean |error|, robust to outliers. MSE = mean error²,
  penalizes large errors. RMSE = sqrt(MSE), in original units. R² = 1 -
  SS_res/SS_tot, fraction of variance explained. Watch for negative R²
  (worse than mean).

**Q218. What is MAPE? When to be careful with it?**
- *Tests:* Regression.
- *Approach:* Mean absolute percentage error. Intuitive (% error), but explodes
  when actual is near 0. Use SMAPE or weighted variants.

**Q219. What is calibration?**
- *Tests:* Probability quality.
- *Approach:* Model's predicted probabilities match observed frequencies.
  Reliability diagram plots predicted vs actual. Calibrate with Platt scaling
  or isotonic regression if needed.

**Q220. When is accuracy the right metric? When is F1 the right metric?**
- *Tests:* Metric selection.
- *Approach:* Accuracy when classes are balanced and errors are symmetric. F1
  (or PR-AUC) when classes are imbalanced or asymmetric costs. Cost-sensitive
  learning when error costs differ.

**Q221. What is NDCG? When is it used?**
- *Tests:* Ranking.
- *Approach:* Normalized Discounted Cumulative Gain — for ranked lists with
  graded relevance. Standard for search and recommendations. Higher = better
  ranking quality.

**Q222. What is MAP (Mean Average Precision)?**
- *Tests:* Information retrieval.
- *Approach:* Average of precision at each relevant item in the ranked list.
  Common for search, RAG, recommendation.

**Q223. What is a lift chart / gain chart?**
- *Tests:* Business metric.
- *Approach:* For churn/response models: of the top X% scored by the model, what
  fraction of positives do we capture? Helps set business thresholds.

**Q224. How do you measure the impact of an ML model in production?**
- *Tests:* Business impact.
- *Approach:* A/B test it against the previous system. Track both ML metrics
  (offline AUC etc.) and business metrics (revenue, conversion). A model with
  great AUC but no business lift is worthless.

**Q225. What's the difference between online and offline evaluation?**
- *Tests:* Real-world gap.
- *Approach:* Offline = on historical test set. Online = live A/B in production.
  Offline is fast, cheap, but doesn't capture distribution shift, novelty
  effects, or interaction with other systems. Always validate online.

### C. Algorithms — regression & classification (Q226–Q250)

**Q226. Explain linear regression. What are its assumptions?**
- *Tests:* Most-asked.
- *Approach:* y = Xβ + ε. Closed form OLS or gradient descent. Assumptions:
  linearity, independence, homoscedasticity (constant variance of errors),
  normality of errors (for inference, not prediction), no multicollinearity.
  Diagnose with residual plots, VIF.

**Q227. What's the difference between OLS and gradient descent for linear regression?**
- *Tests:* Optimization.
- *Approach:* OLS = closed form (X'X)^-1 X'y. Exact but O(n³) in features.
  Gradient descent = iterative, scales to large n. Both give the same
  solution (for linear, no regularization).

**Q228. Explain logistic regression. Why is it a classifier if it has "regression" in the name?**
- *Tests:* Foundational.
- *Approach:* Linear combination passed through sigmoid, output = P(y=1). The
  name comes from the linear part being a "regression" — log-odds are linear in
  X. Trained with cross-entropy loss (MLE).

**Q229. What is the sigmoid function? Softmax?**
- *Tests:* Link functions.
- *Approach:* Sigmoid = 1/(1+e^-x), squashes to (0,1) for binary. Softmax =
  generalization to multiclass, outputs sum to 1 across K classes.

**Q230. What is a decision tree? How does it split?**
- *Tests:* Classic.
- *Approach:* Recursive partitioning. At each node, pick the feature and
  threshold that maximize purity (Gini impurity or information gain / entropy
  reduction). Stops at max_depth, min_samples_leaf, or no improvement.

**Q231. How does Random Forest work? Why is it strong?**
- *Tests:* Ensemble.
- *Approach:* Many decision trees, each trained on a bootstrap sample with
  random feature subsets. Average predictions (regression) or vote
  (classification). Reduces variance (each tree overfits differently). Robust,
  handles mixed features, gives feature importances. Doesn't extrapolate.

**Q232. What is bagging vs boosting?**
- *Tests:* Ensembles.
- *Approach:* Bagging (Random Forest) = train many models in parallel on
  bootstrap samples, average. Reduces variance. Boosting (XGBoost) = train
  sequentially, each correcting the previous, on residuals. Reduces bias. Can
  overfit if too many rounds.

**Q233. How does XGBoost / LightGBM work?**
- *Tests:* Most-used in industry.
- *Approach:* Gradient boosting with second-order Taylor approximation
  (XGBoost) or histogram binning (LightGBM). Trees added one at a time to
  minimize loss. Regularization via tree complexity penalty. Handles NaNs
  natively. Tune: learning_rate, max_depth, n_estimators, subsample,
  colsample_bytree.

**Q234. What is the difference between XGBoost and LightGBM?**
- *Tests:* Tooling.
- *Approach:* LightGBM uses leaf-wise growth (vs depth-wise), histogram
  binning, faster on large data. XGBoost is more mature, often slightly
  better on small/structured data. Try both.

**Q235. What is a Support Vector Machine? When to use it?**
- *Tests:* Classic.
- *Approach:* Finds hyperplane maximizing margin between classes. Kernel
  trick for non-linear (RBF, polynomial). Good for small-to-medium data,
  high-dim sparse (text). Slow on large n. Less popular in deep learning era
  but still solid.

**Q236. What is k-NN? What's the curse of dimensionality here?**
- *Tests:* Lazy learning.
- *Approach:* Classify a point by majority vote of its k nearest neighbors. No
  training. Slow at inference, sensitive to feature scaling, fails in high-dim
  because all points become "equidistant."

**Q237. What is Naive Bayes? When is it useful?**
- *Tests:* Probabilistic.
- *Approach:* P(y|X) ∝ P(y) * ∏ P(xi|y) (naive = features independent given y).
  Fast, works with small data, surprisingly good for text (spam, sentiment).
  Independence assumption is often violated but the model is still useful.

**Q238. What is a recommendation system? Content-based vs collaborative vs hybrid?**
- *Tests:* You did a Netflix project — know this deeply.
- *Approach:* Content-based = recommend items similar to what user liked,
  using item features (your Netflix project). Collaborative = "users like you
  also liked..." (matrix factorization, user-item interactions). Hybrid =
  combine both. Cold start is the main challenge for collaborative.

**Q239. Explain matrix factorization for recommendations.**
- *Tests:* Advanced recsys.
- *Approach:* Approximate user-item interaction matrix R ≈ U'V (low-rank).
  Latent factors capture hidden preferences. ALS or SGD for training. Surprise
  library, implicit library. Add biases (user, item, global).

**Q240. How does a content-based recommender work step by step?**
- *Tests:* You did this.
- *Approach:* (1) Build item feature vectors (text → TF-IDF, categorical →
  one-hot). (2) Compute similarity (cosine). (3) For a target item, rank others
  by similarity. (4) For a user with history, aggregate similarities to
  liked items.

**Q241. What is cosine similarity vs dot product vs Euclidean distance?**
- *Tests:* Distance metrics.
- *Approach:* Dot product = sum(xi*yi), sensitive to magnitude. Cosine = dot /
  (||x|| * ||y||), only direction, range [-1,1]. Euclidean = L2 distance,
  sensitive to scale. For normalized embeddings, dot = cosine.

**Q242. What is TF-IDF? When is it the right tool?**
- *Tests:* You used this.
- *Approach:* TF = frequency in doc. IDF = log(N / df). Product = high when
  term is frequent in this doc but rare in corpus. Good baseline for text
  classification, search, content-based rec. Loses semantic similarity
  (synonyms).

**Q243. Word2Vec vs GloVe vs FastText vs sentence transformers?**
- *Tests:* Embeddings depth.
- *Approach:* Word2Vec = shallow NN, context-based embeddings. GloVe = global
  co-occurrence matrix factorization. FastText = subword-aware (handles
  misspellings, rare words). Sentence transformers = transformer-based, capture
  sentence meaning, SOTA for semantic similarity.

**Q244. What is an Isolation Forest? When to use it?**
- *Tests:* You're building this.
- *Approach:* Random trees, anomalies are isolated quickly (short path lengths).
  Unsupervised. Fast, handles high-dim. Good first-line anomaly detector.

**Q245. What is DBSCAN? Why use it over KMeans?**
- *Tests:* You're building this.
- *Approach:* Density-based. Groups dense regions, marks sparse as noise. Doesn't
  need K. Finds arbitrary shapes. KMeans needs K and assumes spherical clusters
  and no noise. For unknown-K data with noise, DBSCAN wins.

**Q246. What is a silhouette score? How to interpret?**
- *Tests:* Cluster eval.
- *Approach:* For point i: s(i) = (b - a) / max(a, b) where a = avg distance to
  same cluster, b = min avg distance to next-closest cluster. Range [-1, 1].
  > 0.5 good, 0.2–0.5 weak, < 0.2 poor. Use to pick K in KMeans.

**Q247. What's the elbow method?**
- *Tests:* KMeans K selection.
- *Approach:* Plot inertia (sum of squared distances) vs K. Look for the "elbow"
  where adding more clusters stops helping much.

**Q248. How would you choose between classification algorithms?**
- *Tests:* Practical.
- *Approach:* Start with logistic regression (baseline, interpretable). Tree-based
  (RF, XGBoost) for tabular data with mixed types and non-linearities. SVM for
  small/medium clean data. Neural nets for images, text, audio, large data.
  Always benchmark on validation.

**Q249. What is a baseline model and why is it important?**
- *Tests:* Discipline.
- *Approach:* A simple reference (predict mean, predict majority class, logistic
  regression on raw features). If your fancy model can't beat the baseline, it
  has no value. Always establish one first.

**Q250. When would you use a neural network vs a tree-based model?**
- *Tests:* Model selection.
- *Approach:* Trees for tabular (usually win with less data, more
  interpretable). NN for images, text, audio, video, large datasets, sequence
  modeling. Try both — you might be surprised.

### D. Time series & specialized (Q251–Q260)

**Q251. What's the difference between time series forecasting and regression?**
- *Tests:* Time series.
- *Approach:* Time series = ordered, autocorrelation, temporal dependencies,
  trend/seasonality. Can't use standard CV (shuffling destroys order). Use
  walk-forward / time series split.

**Q252. What is stationarity? How do you test for it?**
- *Tests:* Time series.
- *Approach:* Mean, variance, autocorrelation constant over time. Test with
  ADF (Augmented Dickey-Fuller) or KPSS. Make non-stationary with
  differencing, log, seasonal decomposition.

**Q253. Explain ARIMA. What are p, d, q?**
- *Tests:* Classical time series.
- *Approach:* AR(p) = autoregressive (p lags). I(d) = differencing order. MA(q)
  = moving average (q error lags). Pick via ACF/PACF plots or auto_arima.
  Assumes stationarity after differencing.

**Q254. What is Prophet? When is it a good choice?**
- *Tests:* Modern time series.
- *Approach:* Facebook's library. Decomposable: trend + seasonality + holidays +
  error. Robust to missing data, easy to use, good baseline. Less flexible
  than custom ML for unusual patterns.

**Q255. What is walk-forward validation?**
- *Tests:* Time series CV.
- *Approach:* Train on [0, t], validate on [t+1, t+h]. Slide forward. Never
  random shuffle. Mimics real forecasting.

**Q256. What is anomaly detection? List 5 algorithms.**
- *Tests:* You're building this.
- *Approach:* Statistical: z-score, IQR, Grubbs. ML: Isolation Forest, LOF,
  One-Class SVM, autoencoders, density-based (DBSCAN noise). Deep: VAE.
  Pick based on data type and labeled/unlabeled.

**Q257. What is concept drift? Model drift?**
- *Tests:* Production ML.
- *Approach:* Concept drift = P(y|X) changes over time. Model drift = model
  performance degrades (could be data or concept). Detect by monitoring
  distributions and metrics. Mitigate with periodic retraining, online
  learning, or champion-challenger.

**Q258. What is the cold start problem in recommender systems?**
- *Tests:* Real-world recsys.
- *Approach:* New user or new item has no history, so collaborative filtering
  fails. Fixes: content-based fallback, ask for preferences on signup,
  popular items, hybrid model. Common interview question for any recsys
  project.

**Q259. What is the difference between online and batch learning?**
- *Tests:* Production.
- *Approach:* Batch = train on full dataset periodically. Online = update on
  each new observation. Mini-batch = compromise (SGD with batches).
  Online suits streaming and concept drift; batch is simpler and more stable.

**Q260. What is multi-armed bandit? How does it relate to A/B testing?**
- *Tests:* Experimentation depth.
- *Approach:* Bandits = explore-exploit, allocate traffic to the best
  performing arm while still exploring. Use ε-greedy, UCB, Thompson sampling.
  Faster learning than A/B at the cost of not having a clean statistical
  comparison. Hybrid: A/B then bandit for the winning arm.

---

## 6. Deep Learning basics — 25 questions

**Q261. What is a neural network? Forward and backward propagation?**
- *Tests:* Foundational.
- *Approach:* Layered weighted sums + non-linear activations. Forward = compute
  output. Backward = chain rule to compute gradients of loss w.r.t. each
  weight. Update weights with optimizer (SGD, Adam).

**Q262. What are activation functions? Compare ReLU, sigmoid, tanh, GELU.**
- *Tests:* Basics.
- *Approach:* ReLU = max(0,x), fast, default for hidden. Sigmoid = (0,1), for
  output binary. Tanh = (-1,1), zero-centered. GELU = smooth ReLU, used in
  transformers. Sigmoid/tanh suffer vanishing gradients.

**Q263. What is the vanishing gradient problem?**
- *Tests:* Depth challenges.
- *Approach:* In deep networks, gradients shrink through layers, early layers
  stop learning. Mitigations: ReLU, batch norm, residual connections
  (ResNet), LSTM/GRU for RNNs.

**Q264. What is batch normalization? Layer norm?**
- *Tests:* Normalization.
- *Approach:* BatchNorm = normalize activations across batch. LayerNorm =
  normalize across features (used in transformers). Stabilizes training,
  allows higher learning rates.

**Q265. What is dropout? How does it help?**
- *Tests:* Regularization.
- *Approach:* Randomly zero out fraction of activations during training.
  Prevents co-adaptation, acts as ensemble. Inference: use full network. Don't
  use with BatchNorm (use one or the other).

**Q266. Explain the Adam optimizer. Why is it popular?**
- *Tests:* Optimizers.
- *Approach:* Adaptive moment estimation — combines momentum (first moment) and
  RMSProp (second moment). Per-parameter learning rates. Works well out of
  the box for most problems.

**Q267. SGD vs Adam vs RMSprop?**
- *Tests:* Optimizer choice.
- *Approach:* SGD = baseline, often best with good LR schedule. Adam = faster
  convergence, good default. RMSprop = good for RNNs. For transformers, AdamW
  (decoupled weight decay) is standard.

**Q268. What is a CNN? When is it the right choice?**
- *Tests:* Architecture.
- *Approach:* Convolutional layers (learnable filters) + pooling. For images,
  video. Translation-equivariant. Replaced fully-connected for vision.

**Q269. What is an RNN? Why do LSTM and GRU exist?**
- *Tests:* Sequence.
- *Approach:* RNN = hidden state propagates through time. Suffers vanishing
  gradient. LSTM = gated cell state (forget, input, output gates). GRU =
  simplified (reset, update gates). For long sequences, transformers have
  largely replaced RNNs.

**Q270. What is the attention mechanism?**
- *Tests:* Core concept.
- *Approach:* Compute a weighted sum of values, where weights come from a
  compatibility function between a query and keys. Allows focusing on
  relevant context. Foundation of transformers.

**Q271. What is a transformer? High level.**
- *Tests:* Modern architecture.
- *Approach:* Self-attention + feed-forward + residual + norm. Encoder
  (BERT-style) for understanding, decoder (GPT-style) for generation. Highly
  parallel, handles long context with positional encodings.

**Q272. What is fine-tuning vs training from scratch?**
- *Tests:* Transfer learning.
- *Approach:* Fine-tune = start from pre-trained weights, adjust for your task
  with small data + low LR. From scratch = random init, needs lots of data.
  Fine-tune is the default for NLP and vision.

**Q273. What is the difference between BERT and GPT?**
- *Tests:* LLM basics.
- *Approach:* BERT = encoder, bidirectional, masked LM, good for
  classification/QA/embeddings. GPT = decoder, left-to-right, causal LM, good
  for generation. Both are transformers.

**Q274. What is RAG?**
- *Tests:* Modern LLM apps (relevant to your Claude project).
- *Approach:* Retrieval-Augmented Generation. Retrieve relevant chunks from a
  vector DB or search, prepend to LLM prompt. Grounds answers in your data,
  reduces hallucination, allows fresh knowledge without retraining.

**Q275. What is prompt engineering? Give 3 techniques.**
- *Tests:* Practical LLM.
- *Approach:* (1) Zero-shot: just the task. (2) Few-shot: examples in the
  prompt. (3) Chain-of-thought: "think step by step." (4) Role prompting. (5)
  Structured output (JSON schema).

**Q276. What is tokenization? BPE, WordPiece?**
- *Tests:* LLM internals.
- *Approach:* Splitting text into tokens fed to the model. BPE (Byte Pair
  Encoding) = greedy merge of frequent pairs. WordPiece = similar, used by
  BERT. SentencePiece = language-agnostic. Token count = ~0.75 words for
  English.

**Q277. What is the context window of an LLM?**
- *Tests:* Practical.
- *Approach:* Max tokens the model can attend to in one call. Older = 2K-4K,
  modern = 100K-1M. Larger = more memory and slower attention (quadratic).
  Truncation or summarization needed beyond.

**Q278. What is hallucination? How do you reduce it?**
- *Tests:* LLM production.
- *Approach:* Model generates plausible but false info. Reduce: RAG, grounding
  instructions, citations, low temperature, structured output, self-consistency,
  human-in-the-loop. Cannot eliminate — your job is to limit it.

**Q279. What are temperature and top-p in LLM sampling?**
- *Tests:* Generation control.
- *Approach:* Temperature scales logits before softmax. 0 = greedy/deterministic.
  1 = full distribution. Low = factual/deterministic. Top-p (nucleus) = sample
  from top tokens whose cumulative prob ≥ p. 0.9 is common. Lower = more
  focused.

**Q280. What is RLHF? DPO?**
- *Tests:* Alignment.
- *Approach:* RLHF = train reward model on human preferences, then RL (PPO)
  the LLM to maximize it. Expensive and unstable. DPO = direct preference
  optimization, no reward model, more stable, becoming default.

**Q281. What is LoRA? Why is it used?**
- *Tests:* Fine-tuning.
- *Approach:* Low-Rank Adaptation — add small low-rank matrices to each layer,
  freeze base weights. Train only the adapters. 100x fewer params, fits on one
  GPU, easy to swap. Foundation of PEFT (parameter-efficient fine-tuning).

**Q282. What is quantization in the context of LLMs?**
- *Tests:* Deployment.
- *Approach:* Reduce precision of weights (FP16 → INT8 → INT4). Smaller model,
  faster inference, slight quality loss. Common: GGUF, GPTQ, AWQ for local
  inference.

**Q283. What is the difference between inference latency and throughput?**
- *Tests:* Production.
- *Approach:* Latency = time for one request. Throughput = requests per second
  the system serves. Batching increases throughput, may increase latency. Pick
  based on use case (chat = latency, bulk = throughput).

**Q284. How would you serve an LLM in production?**
- *Tests:* MLOps.
- *Approach:* vLLM, TGI, Triton, or managed (Anthropic, OpenAI APIs). Add
  caching (prompt + response), rate limiting, retries, observability, fallbacks.

**Q285. What is a vector database? Name 3.**
- *Tests:* RAG infra.
- *Approach:* Stores embeddings, supports fast nearest-neighbor search
  (cosine, dot, L2). Examples: Pinecone, Weaviate, Qdrant, Milvus, pgvector.
  Use for RAG, semantic search, similarity.

---

## 7. Project deep dive — Opac Games

> "Collected and synthesized data from Google Play Store, Google Analytics,
> and 3 advertising platforms to surface growth opportunities, contributing
> to a 15% increase in MAU." "Leveraged Firebase in-app behavior data..."
> "Applied Google NLP tools to analyze 1,000+ user reviews..."

**Q286. Walk me through the Opac Games project end to end.**
- *Approach:* STAR. S: gaming app with growth plateau. T: find growth levers.
  A: integrated data from Play Console, GA, Firebase, 3 ad platforms; ran
  cohort and funnel analysis; NLP on 1000+ reviews; ASO experimentation.
  R: +15% MAU, +25% CTR, +35% positive reviews, +12 ranking positions.

**Q287. What data sources did you integrate? How did you reconcile schemas?**
- *Approach:* 5+ sources, each with different IDs (device ID, user ID, GA
  client ID, ad platform user ID). Built a unified user key (hashed email/phone
  fallback to device). Schema mapping doc, data quality checks (nulls,
  freshness, dedup).

**Q288. How did you measure the +15% MAU? What was the control?**
- *Approach:* Compared MAU before vs after the changes you made, with a
  reasonable baseline window. Be honest if there's no formal A/B test —
  pre/post with like-for-like period, or holdout cohort.

**Q289. What was the funnel you analyzed? Where was the biggest drop-off?**
- *Approach:* Typical app: impression → install → signup → activation (key
  action) → retained D7/D30. Identify the worst step (e.g., install→signup
  40% drop) and root cause (friction in onboarding flow).

**Q290. How did you do the NLP on 1,000+ reviews? What model? What was the output?**
- *Approach:* Google NLP API (entity extraction, sentiment). Could mention
  alternatives: VADER, TextBlob, BERT. Output: themes (UI, performance,
  pricing), sentiment per theme, prioritized action list.

**Q291. What is ASO? What specific changes did you recommend?**
- *Approach:* App Store Optimization — title, subtitle, description, keywords,
  screenshots, reviews. Specific changes likely: keyword-rich title,
  A/B-tested icons/screenshots, prompt in-app for reviews.

**Q292. How do Google Analytics, Firebase, and Play Console data differ? Why use all three?**
- *Approach:* GA = web/event tracking, marketing attribution. Firebase = app
  events, crash, push, in-app behavior. Play Console = install/uninstall
  source, store listing perf, ratings. Each covers gaps the others don't.

**Q293. If you had 10x more data, what would you do differently?**
- *Approach:* Real-time pipeline (streaming), ML-based user LTV prediction,
  personalized recommendations, churn prediction model. Event-level
  processing instead of aggregated.

**Q294. What was the most challenging data quality issue you hit?**
- *Approach:* Tell a real story — duplicate events from SDK retries, timezone
  mismatches, missing attribution due to ad blocker, late-arriving install
  data. How you detected and fixed it.

**Q295. What business decision did your analysis directly influence?**
- *Approach:* Specific decision (e.g., "we paused ad spend on channel X and
  reallocated to Y, projected +X% ROI"). If you can name a dollar or
  percentage impact, that's gold.

---

## 8. Project deep dive — InsightFlow (Data Warehouse)

> "Medallion-based Data Warehouse (Bronze → Silver → Gold) with SQL ETL
> pipelines, data quality rules, and Star Schema." "79K+ records from 6
> source tables." "100% data accuracy across all layers." "12+ business KPIs."

**Q296. Walk me through the InsightFlow architecture.**
- *Approach:* Sources (CRM + ERP CSV) → Bronze (raw, append-only, schema-on-read)
  → Silver (cleaned, deduped, conformed, joined) → Gold (aggregated KPIs,
  star schema). Tools: SQL, possibly dbt or stored procs. Dashboard on top.

**Q297. Why Medallion architecture vs a single clean table?**
- *Approach:* Traceability — if a KPI is wrong, you can replay from Bronze.
  Flexibility — different teams need different levels. Quality — bad data
  quarantined at Silver, doesn't pollute Gold. Cost — Bronze on cheap
  storage, Gold on fast storage.

**Q298. What is a star schema? Draw it for InsightFlow.**
- *Approach:* Fact table in center (sales) with foreign keys to dims
  (customer, product, date, region). Each dim is a flat table. Snowflake
  would normalize dims further. Star = fewer joins, faster for BI.

**Q299. What 12 KPIs did you build? Why those?**
- *Approach:* Typical: Revenue, MoM/QoQ/YoY growth, AOV, retention rate, new
  vs returning customers, top products, top regions, churn rate, gross
  margin, customer LTV. Tie each to a stakeholder question.

**Q300. How did you achieve "100% data accuracy"?**
- *Approach:* Define "accuracy" — referential integrity (FK always matches
  PK), no nulls in required fields, no duplicates, values in expected
  ranges. Automated tests after each ETL: row counts, sum of revenue, null
  percentages, FK violation count. CI on the SQL.

**Q301. What data quality checks did you implement?**
- *Approach:* Common: not_null, unique, accepted_values, range checks, FK
  checks, row count anomaly detection, freshness checks, schema change
  detection. In dbt these are tests; in raw SQL they're separate test
  scripts.

**Q302. What would you do if the source schema changes?**
- *Approach:* Schema evolution strategy. Use schema registry or version the
  bronze table. New columns → add with default. Renamed/removed columns →
  alert, coordinate with source team. Test in staging first.

**Q303. If you had to scale this to 100x the data, what would change?**
- *Approach:* Move from batch SQL to dbt + a cloud warehouse (Snowflake,
  BigQuery, Redshift). Use incremental models, not full refreshes.
  Partition by date. Consider streaming for Bronze. Materialize Gold as
  tables, not views.

**Q304. Why use a star schema for Gold instead of a single wide table?**
- *Approach:* Storage efficiency (dim tables normalized), query speed
  (smaller fact table scans, columnar), flexibility (add a new dim
  without rewriting the fact), BI tool friendliness (Power BI / Tableau
  prefer star).

**Q305. What's the difference between ETL and ELT? Why pick one?**
- *Approach:* ETL = transform before load (traditional, on-prem). ELT = load
  raw, transform in the warehouse (cloud, modern). ELT leverages cheap
  warehouse compute, makes raw data available for ad hoc exploration.
  InsightFlow is essentially ELT at the SQL layer.

**Q306. How would you test your ETL pipelines?**
- *Approach:* Unit tests on individual transformations (input → expected
  output). Integration tests on the full pipeline. Data tests (row counts,
  schemas, value distributions). dbt tests fit naturally. CI runs them on
  every change.

---

## 9. Project deep dive — ZestyEats

> "Interactive Power BI dashboard analyzing 50K+ food delivery records,
> visualizing order volumes, average delivery times, and restaurant
> performance across 15+ metrics." "Uncovered peak ordering patterns and
> delivery bottlenecks through time-series analysis, generating
> recommendations that could reduce average delivery time by 18%."

**Q307. Walk me through the ZestyEats project.**
- *Approach:* STAR. S: 50K delivery records, no unified view. T: dashboard
  for ops to identify bottlenecks. A: Power BI dashboard, 15+ metrics, time
  series analysis on order timing. R: identified peak patterns,
  recommended changes for 18% delivery time reduction.

**Q308. What are the 15+ metrics? Categorize them.**
- *Approach:* Group: Volume (orders/day, orders/restaurant), Performance
  (avg delivery time, on-time rate), Quality (cancellation rate, complaint
  rate), Revenue (AOV, GMV). Knowing categories shows you think
  systematically.

**Q309. How did you identify "peak ordering patterns"?**
- *Approach:* Time series: orders by hour of day, day of week, month. Use
  line/heatmap charts. Compare weekday vs weekend. Find the top 3 peak
  windows. Cross with restaurant/region.

**Q310. How did you identify "delivery bottlenecks"?**
- *Approach:* Decompose delivery time: prep time, dispatch time, travel
  time. Find the longest segment by restaurant/area. If prep > travel,
  it's a restaurant issue; if travel, it's a routing/area issue.

**Q311. The "18% delivery time reduction" — was that real or hypothetical?**
- *Approach:* Be honest. If hypothetical, say so: "based on the gap between
  average and top quartile, we estimated the headroom." If a real change
  was implemented and measured, give the before/after.

**Q312. What chart types did you use and why?**
- *Approach:* Time series → line chart. Geographic → map. Comparison →
  bar/column. Distribution → histogram/box. Composition → stacked bar/pie
  (sparingly). KPI → card/tile. Slicers for filters. Cross-filtering
  between visuals.

**Q313. How do you make a Power BI dashboard fast on a large dataset?**
- *Approach:* Import mode with aggregations, star schema, disable auto
  date hierarchies, use measures (not calculated columns) for aggregates,
  reduce columns, incremental refresh for fact tables, consider DirectQuery
  with aggregations.

**Q314. What's the difference between a measure and a calculated column in Power BI?**
- *Approach:* Calculated column = computed at refresh, stored in the model,
  row context. Measure = computed at query time, filter context, DAX.
  Measures for aggregations; columns for slicers, axes, row-level
  filtering.

**Q315. Explain DAX basics — CALCULATE, FILTER, ALL, RELATED.**
- *Approach:* CALCULATE = change filter context. FILTER = return table
  matching condition. ALL = remove filters from a table. RELATED = look
  up a value from a related table (1-to-many direction).

**Q316. How do you handle slowly changing dimensions in Power BI?**
- *Approach:* Use a date-effective versioned dim (valid_from, valid_to).
  Build measures that filter to the "as-of" date. Or use Role-Playing
  Dimensions with USERELATIONSHIP.

**Q317. What would you improve about this project if you started over?**
- *Approach:* Real-time refresh, row-level security for regional
  managers, drill-through to restaurant detail, embedded analytics in
  their internal tool, alerts on KPI anomalies (Power BI alerts),
  paginated reports for monthly PDFs.

---

## 10. Project deep dive — Netflix Recommendation System

> "Unsupervised NLP pipeline using TF-IDF vectorization and PCA
> dimensionality reduction to cluster 8,800+ Netflix titles into 25 content
> groups based on textual similarity." "NLTK for preprocessing." "85%+
> relevance accuracy."

**Q318. Walk me through the Netflix recommendation system end to end.**
- *Approach:* STAR. S: content-based rec on Netflix-style catalog. T: group
  titles into meaningful clusters. A: NLTK preprocess, TF-IDF vectorize
  (12 feature cols), PCA for visualization, KMeans/DBSCAN cluster, name
  clusters by top terms. R: 25 groups, used for "more like this." 85%+
  manual relevance eval.

**Q319. Why TF-IDF and not BERT/sentence transformers?**
- *Approach:* Portfolio context — TF-IDF is the right baseline: fast,
  interpretable, works on small data, easy to explain. Honest acknowledgment
  that embeddings would give better semantic quality. Many interviewers
  respect "I used the simpler method first, here's what I'd add next."

**Q320. Why PCA? Did you use it for clustering or just visualization?**
- *Approach:* Common mistake: clustering on PCA components. PCA loses
  information; better to cluster in original TF-IDF space (sparse) or
  SVD/TruncatedSVD first (works on sparse). PCA = Euclidean, wrong for
  cosine. Use TruncatedSVD on TF-IDF.

**Q321. How did you choose 25 clusters?**
- *Approach:* Elbow method on inertia, silhouette score across K values,
  domain knowledge (Netflix has known genre buckets). Try KMeans with K=25
  and report.

**Q322. How did you measure 85% relevance accuracy?**
- *Approach:* Spot-check: for 20 clusters, sample 5 titles, ask "do these
  belong together?" Count agreement. Honest if it was manual/small sample.
  Acknowledge it should be A/B tested for real product use.

**Q323. What was the difference between KMeans and DBSCAN here?**
- *Approach:* KMeans needs K, gives 25 clusters even if 25 isn't natural.
  DBSCAN finds the natural number but you'd need to tune eps. For a fixed
  K with mostly clean clusters, KMeans works.

**Q324. How would you make this into a deployed recommendation API?**
- *Approach:* Precompute cluster centroids / item embeddings offline (job).
  At request time: lookup cluster for a title, return top-N similar (cosine
  on TF-IDF). Cache the precomputed similarity matrix. Wrap in FastAPI
  endpoint. Frontend calls with title ID.

**Q325. What's the cold start problem here? How would you handle a new title?**
- *Approach:* No interaction history. Use only content features (your
  exact approach — this is the strength of content-based). For new users
  with no history, recommend popular titles or by demographic.

**Q326. How do you handle a title that fits multiple clusters?**
- *Approach:* Use soft clustering: KMeans gives distance to each centroid,
  take top-K. Or fuzzy c-means, or mixture models. Or hierarchical and
  return the path up.

**Q327. What's the difference between cosine similarity and dot product here?**
- *Tests:* Distance metric depth.
- *Approach:* TF-IDF vectors are non-negative. Cosine normalizes for
  document length; dot product doesn't. Cosine is the right choice for
  document similarity.

---

## 11. Project deep dive — AI RCA Platform (current)

> Add this to your interviews as: "I'm currently building an AI Product
> Quality Intelligence platform that detects emerging defects in real
> vehicle complaints before they're formally recalled. End-to-end pipeline:
> NHTSA ingestion → embeddings + clustering → anomaly detection → severity
> classification → backtesting against real recalls → Claude-powered RCA
> reports with citations. The moat is the time-travel backtest that
> measures how many days early we alert vs. the actual recall date."

**Q328. Why NHTSA data? Why not synthetic?**
- *Approach:* Real data with real recall dates as ground truth. Proves the
  system works. Synthetic data is a portfolio smell.

**Q329. Explain your backtesting methodology.**
- *Approach:* Time-travel: simulate being at week T, see only data ≤ T, run
  the anomaly detector, log alerts. Compare alert dates to real recall
  dates. Metrics: lead time, precision@10, false-alarm rate, misses.

**Q330. What is your "moat"? Why is the backtest special?**
- *Approach:* Public, reproducible proof. Anyone can re-run it. Distinguishes
  "I built models" from "I proved they work."

**Q331. Why DBSCAN over KMeans?**
- *Approach:* Unknown number of natural clusters, allow noise. KMeans
  forces a K. For unsupervised on real-world data, DBSCAN is more honest.

**Q332. How do you stop the LLM from hallucinating in the RCA reports?**
- *Approach:* Grounding — only cite ODI numbers actually in the prompt.
  Structured output (JSON). Citations clickable. Cost ledger. Cache.

**Q333. What is "anti-hallucination contract" in your project?**
- *Approach:* Every claim in the AI report has a clickable citation to a
  real complaint ID the LLM was shown. If it can't cite, it doesn't claim.

**Q334. Why Claude over open-source LLMs?**
- *Approach:* Best instruction following, native prompt caching, large
  context for many complaints at once, student pack access, production
  quality. Honest about trade-offs (cost, vendor lock-in).

**Q335. What would you do if NHTSA changes their API?**
- *Approach:* Abstraction layer (NhtsaSource interface) — the rest of the
  pipeline doesn't care. Tests on shape, not specific schema. Monitor for
  schema changes; pin schema version.

**Q336. How do you evaluate anomaly detection without labels?**
- *Approach:* Proxies: stability (similar results on similar weeks),
  alignment with backtest (do flagged weeks correspond to pre-recall
  periods?), manual review of top alerts, sanity checks (no false
  positives during known-good periods).

**Q337. What's the biggest limitation of your current system?**
- *Approach:* Honest answer: only English text, only NHTSA sources, only
  US auto industry, no telemetry signals, thresholds are domain-tuned not
  learned, Claude cost scales with cluster count, no real-time ingest yet.

**Q338. If you had 6 more months, what would you build?**
- *Approach:* Add FAA, CPSC, FDA sources (airplanes to appliances).
  Knowledge graph for batch/supplier/component relationships. Online
  ingestion. User feedback loop. Dashboard. Deployed. Open-source the
  backtest harness.

---

## 12. Power BI & Tableau — 25 questions

**Q339. Calculated column vs measure — when to use which?**
- *Approach:* Calculated column = row context, computed at refresh, stored.
  Use for slicers, axes, row-level filters, hierarchy. Measure = filter
  context, computed at query time. Use for aggregations, KPIs, dynamic
  ratios.

**Q340. Explain DAX `CALCULATE`.**
- *Approach:* The most important DAX function. Changes filter context for
  an expression. `CALCULATE(SUM(Sales[Revenue]), Region[Region] = "West")`
  = revenue where Region is West, regardless of outer filter.

**Q341. What is row context vs filter context?**
- *Approach:* Row context = current row, used in calculated columns and
  iterators (SUMX, FILTER). Filter context = active filters from slicers
  and visuals. CALCULATE transitions between them.

**Q342. What's the difference between `SUM` and `SUMX`?**
- *Approach:* SUM aggregates a column. SUMX is an iterator — evaluates
  expression for each row then sums. Use SUMX for expressions
  (`SUMX(Sales, Sales[Qty] * Sales[Price])`).

**Q343. How do you implement row-level security in Power BI?**
- *Approach:* Define roles with DAX filter expressions on a security
  table. `USERELATIONSHIP()` for role-playing dims. Test with "View as
  Role." Combine with App-level RLS for embedding.

**Q344. What are aggregations in Power BI? When to use them?**
- *Approach:* Pre-aggregated tables for high-cardinality facts. DirectQuery
  with aggregation = drill-through from summary to detail. Massive speed
  gain for billion-row tables.

**Q345. What is DirectQuery vs Import vs Live Connect?**
- *Approach:* Import = data copied into Power BI's VertiPaq, fastest,
  scheduled refresh. DirectQuery = live SQL, slow on big data, always
  fresh. Live Connect = connects to an existing AS/SSAS model.

**Q346. Incremental refresh — how and why?**
- *Approach:* Partition fact table by date, only refresh the recent
  partitions. Configure in Power BI Service or with parameters in
  Power Query. Required for > 1GB tables.

**Q347. What's a star schema in Power BI context?**
- *Approach:* Fact (sales, transactions) + Dims (customer, product, date).
  Power BI auto-detects and creates relationships. Filter propagation
  single-direction by default. Avoid snowflake (multiple joins) — it
  hurts performance and confuses users.

**Q348. How do you handle many-to-many relationships?**
- *Approach:* Bridge table with both keys + a weight. Or use a
  relationship with cross-filter direction = both. Or duplicate the
  measure and use USERELATIONSHIP. Each has trade-offs.

**Q349. Tableau LOD — what is it and when to use?**
- *Approach:* Level of Detail expressions: FIXED, INCLUDE, EXCLUDE.
  Compute aggregates at a different granularity than the view. Example:
  `FIXED [Customer]: SUM([Sales])` for per-customer total, no matter
  what's on screen.

**Q350. Tableau table calculations vs calculated fields?**
- *Approach:* Calculated fields = row-level, computed in the data
  pane. Table calculations = partition/peer-aware (running total,
  rank, % of total), computed after aggregation, depend on the view.

**Q351. What is "Show Me" in Tableau? Best practices for chart selection?**
- *Approach:* Use it as a learning tool, not the default. Match chart to
  question: trend → line, comparison → bar, part-to-whole → stacked bar,
  distribution → histogram, correlation → scatter, geo → map, KPI →
  big-number tile.

**Q352. How do you do version control on Power BI reports?**
- *Approach:* Save as .pbix, commit to git (LFS for large files).
  Tabular Editor for model changes. Power BI Project (folder) format
  for git-friendly diff. Deployment pipelines for dev/test/prod.

**Q353. Performance tips for a slow Power BI report?**
- *Approach:* Performance Analyzer → identify slow visuals. Reduce
  columns, remove unused tables, simplify DAX, use measures over
  calculated columns, aggregations, pre-filter in Power Query,
  reduce cardinality, use star schema.

**Q354. How do you test a DAX measure?**
- *Approach:* Tabular Editor or DAX Studio for unit tests. Compare
  measure to expected values from raw SQL. Test edge cases (empty
  filter, single row, all rows). Build a test suite that runs on
  model changes.

---

## 13. ETL & Data Engineering — 25 questions

**Q355. What is ETL vs ELT?**
- *Approach:* ETL = extract, transform, load. Traditional — transform on
  separate server. ELT = extract, load, transform. Load raw, transform
  in the warehouse. Modern cloud DWH makes ELT dominant (Snowflake,
  BigQuery, Redshift).

**Q356. What is a data pipeline orchestrator? Name 2.**
- *Approach:* Tool that schedules, monitors, and recovers data jobs.
  Examples: Airflow (Python DAGs), Dagster, Prefect, Luigi, dbt (for
  SQL transformations).

**Q357. What is idempotency in a data pipeline? Why does it matter?**
- *Approach:* Running the pipeline twice produces the same result. Critical
  for retries, backfills, and correctness. Strategies: use primary keys,
  `MERGE`/`UPSERT`, deterministic seeds, drop+recreate partitions.

**Q358. How do you handle late-arriving data?**
- *Approach:* Accept the event with its event timestamp, not load time.
  Use upserts/merges. Rebuild affected aggregates. Use watermarking.
  Communicate SLA to downstream.

**Q359. What is a slowly changing dimension Type 2?**
- *Approach:* Keep full history by inserting a new row with effective
  dates. Query "as of" date. Most flexible. Risks: row count grows,
  joins need to pick the right version.

**Q360. How do you backfill a pipeline?**
- *Approach:* Identify affected partitions/dates. Run pipeline for the
  historical range with a date parameter. Verify against known good
  values. Schedule forward from current date.

**Q361. What's a data contract?**
- *Approach:* Agreement between producer and consumer: schema, SLAs,
  semantics, owner. Reduces breakages, makes data products
  independent. Increasingly common in modern data teams.

**Q362. What's the difference between batch and stream processing?**
- *Approach:* Batch = high-throughput, high-latency, periodic. Stream =
  low-latency, event-by-event. Choose by freshness requirement and
  cost. Often hybrid (Lambda/Kappa architecture).

**Q363. What is a data lake? Data lakehouse? Data warehouse?**
- *Approach:* Lake = raw files (S3), schema-on-read, cheap, messy.
  Warehouse = structured, schema-on-write, expensive, fast queries.
  Lakehouse = lake + table format (Delta, Iceberg) = cheap + SQL +
  ACID. Modern direction.

**Q364. What is partitioning? Bucketing?**
- *Approach:* Partitioning = split table by a column value (date,
  region) for fast filter. Bucketing = hash-distribute within
  partition for join performance. Both standard in Hive/Spark/
  BigQuery/Snowflake.

**Q365. What is a DAG in pipeline orchestration?**
- *Approach:* Directed Acyclic Graph — tasks as nodes, dependencies as
  edges, no cycles. Airflow, Dagster, Prefect all use this. Determines
  execution order and parallelism.

**Q366. What is change data capture (CDC)?**
- *Approach:* Capture row-level changes from a source DB (inserts,
  updates, deletes) and stream them downstream. Tools: Debezium, AWS
  DMS, Fivetran. Used for real-time warehouse sync.

**Q367. How do you ensure data quality in a pipeline?**
- *Approach:* Tests at each stage: schema, nulls, ranges, uniqueness,
  referential integrity, row counts, value distributions. Fail the
  pipeline on violation. Quarantine bad rows. Alert on anomalies.

**Q368. What is a feature store?**
- *Approach:* Centralized repo for ML features. Online (low-latency
  for serving) + offline (for training). Ensures train/serve parity.
  Examples: Feast, Tecton, Databricks Feature Store. Especially
  valuable at scale.

**Q369. What is data lineage? How do you track it?**
- *Approach:* From source → transformation → final table. Tools: dbt
  docs, OpenLineage, DataHub, Atlan, Unity Catalog. Needed for trust,
  debugging, and compliance.

**Q370. How do you secure a data pipeline?**
- *Approach:* Encryption at rest and in transit. IAM / RBAC at every
  stage. Secrets in vault, not code. PII handling (tokenization,
  masking). Audit logs. Network isolation (VPC, private endpoints).
  Least privilege.

---

## 14. System design — 15 questions

**Q371. Design a real-time analytics dashboard for an e-commerce site.**
- *Approach:* Stream events → Kafka → Flink/Spark Streaming → ClickHouse/
  Druid/Pinot → dashboard. Batch layer for historical aggregates. SLA:
  < 5 sec freshness. Discuss cardinality, retention, query patterns.

**Q372. Design a churn prediction system.**
- *Approach:* Define churn (no purchase in 60 days). Source data:
  usage, support, billing. Features: RFM, NPS, tickets, login
  frequency. Train classifier (XGBoost). Score weekly. Action:
  route to retention team. A/B test interventions. Refresh model
  monthly.

**Q373. Design a fraud detection system for transactions.**
- *Approach:* Rule-based first (high precision, low effort). Then
  ML model (gradient boosting) on features (amount, location, device
  fingerprint, velocity). Score in <100ms (online features from
  Redis). Threshold tuning. Manual review queue. Feedback loop
  (chargeback → retrain).

**Q374. Design a movie/content recommendation system.**
- *Approach:* Two-tower: candidate generation (lightweight, retrieves
  ~1000 from millions) + ranker (heavy, scores 1000 → 50). Candidate
  gen: matrix factorization or two-tower NN. Ranker: gradient
  boosting on rich features (popularity, freshness, user history).
  Online features + offline training. A/B test.

**Q375. Design a data warehouse for an e-commerce company.**
- *Approach:* Sources: OLTP DB, app events, marketing APIs, 3PL.
  Ingestion: CDC + batch. Bronze → Silver → Gold. Star schemas for
  sales, inventory, marketing. Gold served to BI. dbt for
  transformations. Airflow/Dagster for orchestration. Cloud DWH
  (Snowflake/BigQuery).

**Q376. Design an ML platform for a company of 50 data scientists.**
- *Approach:* Feature store, model registry, training infra (K8s +
  GPUs), experiment tracking (MLflow, W&B), model serving (Kserve,
  BentoML, Sagemaker), monitoring (drift, performance), CI/CD for
  models, access control, cost attribution.

**Q377. Design an alerting system for an SRE team.**
- *Approach:* Metrics → time-series DB (Prometheus) → alert rules →
  notification. Avoid alert storms with grouping/routing. Multi-window
  burn rate alerts. On-call rotation. Runbooks attached. Postmortem
  culture.

**Q378. Design a customer segmentation system.**
- *Approach:* Define segments that drive action (RFM, LTV,
  behavioral). Use SQL + clustering (KMeans) for discovery. Mix
  business rules with ML. Update monthly. Push segments to marketing
  tools. A/B test segment-specific campaigns.

**Q379. Design a price optimization system.**
- *Approach:* Combine competitor data, demand elasticity, inventory,
  margin. ML model predicts demand at price points. Constrained
  optimization for final price. A/B test by region. Monitor margin
  and revenue.

---

## 15. Case studies & guesstimates — 20 questions

**Q380. How would you reduce churn by 20%?**
- *Approach:* (1) Define churn precisely. (2) Cohort analysis — when do users
  churn? (3) Root cause — survey, exit interviews, behavioral data.
  (4) Hypothesize interventions (onboarding, re-engagement emails,
  feature changes). (5) Prioritize by impact × effort. (6) A/B test.
  (7) Measure with holdout.

**Q381. A key metric dropped 30% week-over-week. Walk me through your debugging.**
- *Approach:* (1) Confirm the drop (data freshness, dashboard bug?). (2)
  Segment — by product, region, channel, customer type, device. (3)
  Check for seasonality (same week last year?). (4) External events
  (competitor, news, holiday). (5) Internal — release, infra, marketing
  change. (6) Form hypothesis, validate, recommend action, monitor.

**Q382. Estimate the number of Uber rides in Bengaluru per day.**
- *Approach:* Population ~13M. Working-age ~7M. Smartphone users ~70% = ~5M.
  Active ride-hailers maybe 30% = 1.5M. Average 2 trips/week = ~430K trips/day.
  Round to ~400-500K. Show the math, round to clean number, sanity-check
  with known benchmarks (Bengaluru has more cabs than Mumbai per capita).

**Q383. How many pizzas does Domino's sell in India per day?**
- *Approach:* ~1,500 stores in India. Avg ~200 orders/store/day = ~300K
  pizzas/day. Show the layered estimate: stores → orders/store → total.
  Sanity-check vs known revenue / avg ticket.

**Q384. How would you increase a 2% conversion rate to 3%?**
- *Approach:* (1) Funnel analysis to find the worst step. (2) Hypothesize
  causes per step (friction, trust, pricing). (3) Prioritize by impact.
  (4) A/B test the top 2-3 changes. (5) Measure with holdout. Examples:
  simplify checkout, social proof, price anchoring, retargeting.

**Q385. Design a notification system for a food delivery app.**
- *Approach:* What events trigger (order placed, prep started, out for
  delivery, delivered). Channels (push, SMS, in-app). Personalization
  (user's typical cuisine, time of day). Frequency caps to avoid
  fatigue. A/B test templates. Measure: open rate, click rate,
  conversion to order.

**Q386. Your ML model is deployed but conversion drops. Walk me through your investigation.**
- *Approach:* (1) Verify the drop (real vs instrumentation). (2) Check
  model performance metrics (AUC, precision/recall, calibration).
  (3) Check data drift (input feature distributions vs training).
  (4) Check concept drift (target relationship changed). (5) Audit
  recent changes (data pipeline, upstream services). (6) Rollback
  hypothesis. (7) Communicate to stakeholders, then fix.

**Q387. How do you decide if a model is "good enough" to ship?**
- *Approach:* (1) Beats the baseline and the current production system by a
  meaningful margin on offline metrics. (2) Behavior is interpretable
  on edge cases. (3) Latency / cost within budget. (4) A/B test
  shows positive business impact with statistical significance. (5)
  Failure modes are understood and have monitoring.

**Q388. How would you forecast demand for a new product with no history?**
- *Approach:* Analogous products / categories (substitution). Market
  research / surveys. Bass diffusion model. Bottom-up: stores ×
  expected sell-through. Confidence intervals will be wide — say so.

**Q389. A/B test results: variant B has 2% lift, p=0.03. Ship it?**
- *Approach:* Need to know: sample size, duration, primary metric, effect
  on secondary metrics (revenue, retention), segment variance, novelty
  effect risk, implementation cost. p<0.05 doesn't mean ship. Look
  at effect size, CI, and business cost/benefit. If 2% is below
  the threshold you pre-registered AND the CI is wide, don't ship.

**Q390. How do you measure the ROI of a data team?**
- *Approach:* A/B tests attributable to data work. Dashboards' usage and
  decisions made. Models' business impact. Hours saved from automation.
  Customer-side metrics: retention, conversion, cost. Hard to attribute
  precisely; use multiple proxies and triangulation.

**Q391. How would you improve Netflix's recommendation system?**
- *Approach:* Layered approach: candidate generation (matrix
  factorization, two-tower NN) → ranker (gradient boosting on rich
  features) → re-ranker (business rules, diversity, freshness). Add
  contextual bandits for exploration. Evaluate offline (NDCG, MAP) +
  online (watch time, retention). Cold start via content + demographic.

**Q392. Estimate the storage needed to store all tweets for a year.**
- *Approach:* ~500M tweets/day × 500 bytes = 250GB/day raw. × 365 = ~90TB.
  Compressed (Parquet) maybe 30-50TB. Add replicas (3x) = ~150TB. Plus
  derived features and indexes. Round and show layers.

**Q393. How would you detect fake reviews on Amazon?**
- *Approach:* Behavioral signals (account age, review velocity, burst
  patterns, IP/device clustering). Textual signals (similarity to other
  reviews, language patterns, sentiment extremity). Graph signals
  (reviewer-product-buyer network). Combine via classifier. Human
  review queue for borderline. Feedback loop.

**Q394. Build a leaderboard for an online game. Design considerations.**
- *Approach:* Real-time vs near-real-time. Approximate (sorted set with
  Redis ZSET) vs exact (recompute). Window (all-time, weekly).
  Cheating prevention (smurf detection, anomaly detection). Tiebreakers
  (last activity, accuracy). Caching. Read-heavy → optimize for reads.

**Q395. You're given a 1TB CSV. How do you even start?**
- *Approach:* (1) Don't load it all. (2) Look at schema with `head` /
  `wc -l`. (3) Sample 100K rows, inspect, build profile. (4) Push work
  to DuckDB / Polars / Spark. (5) Convert to Parquet. (6) Profile
  missingness, distributions, value counts. (7) Iterate on
  questions, not on the whole file.

**Q396. How would you build a feature for "people you may know"?**
- *Approach:* Graph of users with edges (mutual friends, same company,
  same school, contact import, location). BFS / PageRank to find
  nearby nodes. Rank by number/strength of edges, exclude already
  connected. Privacy: opt-in only. Cold start: import contacts.

**Q397. Your pipeline produces 10M events/day. How do you make sure data quality stays high?**
- *Approach:* Tests at every stage. Schema validation. Null/range
  checks. Uniqueness and FK checks. Freshness SLO. Row count and
  value distribution anomaly detection. Quarantine bad data.
  Alert on violations. Dashboard of quality over time.

**Q398. Design a feature store for an ML team.**
- *Approach:* Offline store (Parquet/Delta in S3 + table format).
  Online store (Redis/DynamoDB for low-latency). Feature
  definitions in code (versioned). Point-in-time correctness for
  training. Feature serving API. Backfill jobs. Monitoring on
  feature distributions and freshness. Feast, Tecton, or
  Databricks Feature Store.

**Q399. Build a tagging system for articles (like Medium tags).**
- *Approach:* Multi-label classification. Text → TF-IDF or
  embeddings → classifier. Hierarchical taxonomy. Pre-defined tag
  set. Use titles + bodies + metadata. Confidence threshold for
  auto-tagging; below threshold, suggest. Human review queue.
  A/B test vs the current manual flow.

**Q400. Estimate query latency for a search at Google scale.**
- *Approach:* Inverted index in memory across billions of docs.
  Query parsed in ~10ms. Top-K retrieval in ~50ms. Re-rank with
  ML in ~100ms. Snippet generation ~20ms. Total: ~200ms p50,
  ~500ms p99. Caching (per query, per user, per shard). CDN
  for static parts.

---

## 16. Behavioral / soft-skill — 20 questions

> These are just as important as technical questions. Use STAR format
> (Situation, Task, Action, Result) with a number attached. Be specific,
> not generic.

**Q401. Tell me about a time you disagreed with a teammate on a technical approach. What happened?**
- *Approach:* Pick a real (or realistic) story. Show you listened, made
  your case with data, accepted the better argument, and the team
  moved forward together. Don't badmouth the other person.

**Q402. Tell me about a time you had to learn a new tool/technology quickly.**
- *Approach:* Show your learning process: docs → tutorial → small project
  → applied to real work. Mention a specific result. This is your
  chance to highlight the AI RCA platform learning curve.

**Q403. Describe a time you found an error in your own analysis. How did you catch it?**
- *Approach:* Own it. Show your verification habits (sanity checks,
  peer review, comparing to source). Mention the fix and the
  process improvement.

**Q404. Tell me about the most impactful project you've worked on. Why?**
- *Approach:* Pick a high-impact one with measurable results. STAR.
  End with what you'd do differently. This is where the AI RCA
  platform will become your answer as it matures.

**Q405. How do you handle stakeholders with conflicting priorities?**
- *Approach:* Listen, align on the underlying problem (not the proposed
  solution), quantify trade-offs, escalate with data if needed.
  Show you can say no with reasoning.

**Q406. Why do you want to transition from Data Analyst to ML Engineer?**
- *Approach:* Specific and honest. "I've spent X time on descriptive
  analytics; I want to move toward building the systems that
  produce the insights, not just report them. The AI RCA platform
  is my proof that I can do this." Avoid bashing your current role.

**Q407. Where do you see yourself in 3-5 years?**
- *Approach:* Show ambition but realism. "Senior ML engineer or
  applied scientist, building production ML systems end-to-end,
  in a domain I care about (manufacturing / quality / industry)."
  Show you've thought about it.

**Q408. Why our company?**
- *Approach:* Specific to the company. Mention their product, recent
  news, a technical challenge they face. Generic answers = red flag.
  For Axion Ray: "your focus on manufacturing quality, the
  backtesting claim on the homepage, the fact that you serve
  automotive and appliances and aviation with one platform."

**Q409. Tell me about a time you had to explain a technical concept to a non-technical person.**
- *Approach:* Show empathy and translation skill. Use analogies.
  Confirm understanding by asking them to explain back.

**Q410. How do you stay updated with the latest in data/ML?**
- *Approach:* Specific sources (papers, blogs, podcasts, X/Twitter
  follows, conferences, Kaggle). Show you actually consume, not
  just list.

**Q411. Tell me about a time you failed. What did you learn?**
- *Approach:* A real, specific failure. Show the lesson, the change
  in process, and ideally the success that came from it. Avoid
  humble-bragging.

**Q412. How do you prioritize when you have multiple deadlines?**
- *Approach:* Impact × urgency, stakeholder importance, dependencies.
  Show you communicate trade-offs and ask for help when needed.

**Q413. Describe your ideal work environment.**
- *Approach:* Match to the company. Small team with ownership =
  great for your growth stage. Be honest if remote is important.

**Q414. How do you handle a project where requirements keep changing?**
- *Approach:* Agile / iterative delivery, fast feedback loops, clear
  communication, modular design that absorbs change.

**Q415. Tell me about a time you went above and beyond your role.**
- *Approach:* Pick something genuine. Volunteering for a hard problem,
  mentoring a junior, building tooling that helped the team. Show
  initiative without seeming like a martyr.

**Q416. What's the most important thing you've learned from a teammate?**
- *Approach:* Show humility and growth. Mention a specific person /
  lesson that changed how you work.

**Q417. How do you know when to ask for help vs figure it out yourself?**
- *Approach:* Time-box effort, identify blockers vs knowledge gaps,
  consider team velocity. Don't spin for days when 30 minutes
  with a senior unblocks you.

**Q418. Tell me about a time you had to give someone difficult feedback.**
- *Approach:* Show you can be kind and direct. Focus on behavior and
  impact, not personality. Show the outcome.

**Q419. How do you document your work?**
- *Approach:* Show the habit. READMEs, runbooks, decision records
  (ADRs), comments on non-obvious code, knowledge base articles.
  Mention a specific example.

**Q420. Why should we hire you over other candidates?**
- *Approach:* Tie your specific strengths to their specific needs.
  Avoid generic. "You need someone who can ship production ML
  in a domain I already understand; I can do that because the
  AI RCA platform proves I can take a project from data to
  model to backtest to deployment."

---

## 17. Resume-specific questions they will ask

> These are guaranteed. For every number on your resume, be ready to
> defend it, qualify it, and explain the methodology.

**Q421. You claim "80% increase in user engagement" at Gnixar — what was the baseline? How measured?**
- *Approach:* Baseline = the prior 90 days. Engagement = active learners
  per week (or whatever the exact metric was). Method: pre/post
  comparison. Be ready to admit if it was estimated vs measured.

**Q422. Your "20% increase in reactivation" at Crio — what did you actually do?**
- *Approach:* Walk through the behavior-based targeting: identified
  grace users with high reactivation probability, targeted them
  with the right intervention. Show the cohort analysis.

**Q423. "100% data accuracy across all layers" in InsightFlow — is that realistic?**
- *Approach:* Define what you tested: referential integrity, no nulls
  in required fields, no duplicates. You didn't test semantic
  accuracy (the right number for the right customer). Clarify
  the scope. Many interviewers will probe this; have the honest
  answer ready.

**Q424. "85%+ relevance accuracy" in Netflix project — how exactly?**
- *Approach:* Manual spot-check on N=100 sampled titles. Reviewer
  asked "do these belong together?" Counted yes. Be ready to
  admit it's not A/B tested, and what proper evaluation would
  look like (NDCG, online A/B).

**Q425. "Cut repeat queries by 30%" at Crio — what methodology?**
- *Approach:* Identified top recurring confusion patterns from
  500+ tickets, recommended curriculum changes. Measured by
  tracking query frequency on the same topic in the period
  after the change. Be ready to discuss how you isolated the
  curriculum effect from other factors.

**Q426. Why did you leave Gnixar? Why are you at Crio now?**
- *Approach:* Honest, positive framing. Early-stage startup, scope
  was good, wanted to grow into a more structured environment
  (or whatever is true). Don't badmouth. Show a coherent story.

**Q427. What's the biggest gap in your resume you want to fix?**
- *Approach:* Honesty wins. "I want more production ML experience;
  that's exactly what the AI RCA platform is for. I also want
  more cloud / data engineering at scale; the platform's
  Phase 9 deployment covers that."

**Q428. Your resume says "B.Tech CSE" — what was your final-year project?**
- *Approach:* Brief and confident. Tie it to something you actually
  built. If it's not on the resume, it wasn't memorable — pivot
  to a side project.

**Q429. Why didn't you do a full-time M.Tech / MS?**
- *Approach:* "I wanted to build production skills over research
  skills; I'm doing a self-directed ML curriculum through the
  AI RCA platform to fill the gap."

**Q430. You're switching from analyst to ML — how do we know you'll be good at production?**
- *Approach:* The platform. "I built a full pipeline, ingested real
  data, trained models, ran a backtest, and produced a measured
  lead time. That's the production skill."

---

## 18. Common mistakes Indian candidates make

> Avoid these. Each is a real, common pattern interviewers see.

1.  **"I don't have a specific number, but it was a lot."** Always have
    a number. Estimate, round, say "approximately." Never leave it
    qualitative when you can quantify.

2.  **Listing 8 tools on the resume and being deep in none.** Pick 3-4
    to be deep in (SQL, Python, one BI tool, one ML library). Others
    are "familiar with." Depth beats breadth.

3.  **Reciting definitions instead of explaining thinking.** Interviewers
    don't want a textbook. They want: "I chose X because Y, the
    trade-off was Z, here's what I'd do differently."

4.  **Not asking questions back.** Always ask 2-3 thoughtful questions
    at the end: "What does the ML platform look like today?", "What
    are the biggest challenges the team is facing?", "How do you
    measure success for this role?" Silence at the end = no signal
    of genuine interest.

5.  **Bad-mouthing past employers or teammates.** Even subtly. The
    interviewer will wonder what you'll say about them next.

6.  **Claiming leadership you didn't have.** "Led a team of 5" when
    you were a contributor. Interviewers find out. Use accurate
    language: "I was the primary analyst on this project" or
    "I coordinated with a small team."

7.  **Forgetting the business context.** "I used XGBoost" without
    saying what business problem it solved. Always start with the
    business question.

8.  **Memorizing code instead of concepts.** Interviewers can tell
    when you've memorized a notebook. They ask "what if X changed?"
    and you freeze. Understand the *principle*, not the syntax.

9.  **No portfolio beyond the resume.** A GitHub with readmes, a
    blog post, a deployed demo. The AI RCA platform gives you all
    three if you finish it.

10. **Not knowing the company's domain.** For Axion Ray, "AI for
    manufacturing quality." For Razorpay, "payments for India."
    For Cred, "rewards for credit card users." Walk in knowing.

11. **Failing to ask clarifying questions on case studies.** "How
    would you reduce churn?" — clarify: what product, what
    definition of churn, what data do we have, what's the
    timeline, what's the cost of intervention.

12. **Saying "I don't know" without follow-up.** Always add: "I
    haven't worked with that directly, but here's how I'd
    approach it" or "let me think through that."

13. **Not preparing for behavioral questions.** Candidates prepare
    only technical, then fumble on "tell me about a time..."
    Pre-write 6-8 STAR stories; reuse them.

14. **Memorized answers to famous questions.** "Define overfitting"
    from a textbook. Interviewers want your words, your examples.

15. **Skipping the post-interview thank-you.** A 3-line email
    reiterating interest and one specific thing you discussed
    is a differentiator.

16. **Faking GitHub activity.** Green-square-padding with empty
    repos. Interviewers look. Better to have 3 real, documented
    projects than 30 empty ones.

17. **Not negotiating the offer.** "Yes" on the spot looks eager;
    counter-offers that are reasonable show maturity. Have a
    number in mind before the offer call.

18. **Treating the resume as fixed.** Tailor for each application.
    3 versions (analyst-heavy, ML-heavy, data-engineering-heavy)
    is the standard.

19. **Forgetting to test the audio/video before remote interviews.**
    The "can you hear me?" intro wastes 5 minutes and sets a
    bad tone.

20. **Not having a "tell me about yourself" answer ready.** Should
    be 90 seconds max. Past → present → future. End with why
    you're here.

---

## 19. Resources for further prep

### Free courses
- **Kaggle micro-courses** — Python, Pandas, ML, feature engineering
  (~15 hours total, used in Phase 0)
- **Google Data Analytics Certificate** (Coursera, audit free) — broad
- **Andrew Ng's Machine Learning Specialization** (Coursera, audit free)
  — the canonical intro
- **Fast.ai Practical Deep Learning** — best practical DL course
- **Made With ML** (madewithml.com) — production MLOps, free
- **StatQuest (YouTube)** — best stats / ML intuition videos

### Books
- *Designing Data-Intensive Applications* (Kleppmann) — every data
  engineer's bible
- *Hands-On Machine Learning* (Géron) — practical scikit-learn + TF
- *The Hundred-Page Machine Learning Book* (Burkov) — quick reference
- *Storytelling with Data* (Knaflic) — for analyst / dashboard work
- *Fundamentals of Data Engineering* (Reis & Housley)

### SQL practice
- **LeetCode SQL** (50+ Easy, 30+ Medium, 20+ Hard)
- **HackerRank SQL** (5-star track)
- **DataLemur** (interview-style SQL)
- **Mode Analytics SQL tutorial**

### ML / DS practice
- **Kaggle competitions** (start with Titanic, House Prices, then
  tabular playground)
- **ML interviews book** (Khorshid) — has the famous 100+ ML
  interview questions
- **Machine Learning System Design** (Huyen) — for senior roles

### Project-specific deep dives
- *RAG vs fine-tuning vs caching* — Anthropic docs, LangChain docs
- *Time series backtesting* — "Advances in Financial Machine
  Learning" by López de Prado
- *Recommender systems* — "Recommender Systems: The Textbook" by
  Aggarwal
- *Data warehousing* — "The Data Warehouse Toolkit" by Kimball

### Interview platforms
- **InterviewBit**, **LeetCode Mock**, **Pramp** — for live practice
- **Exercism** — Python track
- **StrataScratch** — data science SQL + Python

### For your specific transition (Data Analyst → ML)
- *AI Engineering* (Huyen) — current, practical, ships in 2025
- Anthropic's Claude API docs (your tool for Phase 8)
- The AI RCA platform repo itself — your single best proof

### Communities
- r/MachineLearning, r/learnmachinelearning (Reddit)
- r/datascience, r/SQL (Reddit)
- Kaggle discussions
- X (Twitter): follow @karpathy, @AndrewYNg, @rasbt, @jeremyphoward,
  @huggingface, @AnthropicAI
- LinkedIn: 30-day ML Engineer content, follow hiring managers at
  target companies

---

## Final note

You have a real plan (Master Plan v2), real data sources (NHTSA), a real
moat (the backtest), and now a real interview-prep document. The three
together are what make you a different candidate.

When you finish Phase 7 and have the backtest table, that single artifact
will answer 50 of the 420 questions in this guide before they're asked.

Good luck, Rahul. Go build the thing.