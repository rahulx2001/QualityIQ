"""Gate G0 — build data/nhtsa.duckdb with the six frozen tables Qubot depends on.

This is the "phase that owns it" producing its artifact (§2 of qubot_extension_v3.md).
Source of truth is the REAL NHTSA data already ingested in v2/data/quality_intelligence.db
(complaints + recalls). The three derived tables are generated deterministically here so
the schema G0 freezes is reproducible from a clean clone:

  complaints          normalized 1-row-per-complaint (spec column names)
  recalls             normalized 1-row-per-recall
  weekly_anomalies    Phase-3 rolling z-score spikes  (make, model, component, week)
  clusters            Phase-5 TF-IDF + KMeans themes  (cluster_id, theme_label)
  cluster_assignments Phase-5 odi_number -> cluster_id
  backtest_results    Phase-7 replay: anomalies matched to real recalls (lead time)

Determinism: fixed random_state everywhere; no wall-clock in the data.
Run:  .venv/bin/python -m scripts.build_nhtsa_duckdb
"""
from __future__ import annotations

import os

import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

SRC_DB = "v2/data/quality_intelligence.db"
OUT_DB = "data/nhtsa.duckdb"

# Analysis window: NHTSA data has garbage dates (year 1917). Keep a sane modern window.
MIN_DATE = "2015-01-01"
ROLLING_WEEKS = 8          # Phase-3 trailing window
MIN_HISTORY = 4            # need >= this many prior weeks before we trust a z-score
N_CLUSTERS = 14            # Phase-5 doc: "HDBSCAN found ~14 clusters"; we fix K for determinism
BACKTEST_LOOKBACK_DAYS = 365
BACKTEST_ZSCORE = 3.0


def _load_source(cap_per_model: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    src = duckdb.connect(SRC_DB, read_only=True)
    complaints = src.execute(
        f"""
        SELECT
            odiNumber                                          AS odi_number,
            make, model,
            CAST(modelYear AS INTEGER)                         AS model_year,
            upper(trim(split_part(components, ',', 1)))        AS component,
            components                                         AS components_raw,
            COALESCE(summary, '')                              AS summary,
            crash, fire,
            CAST(numberOfInjuries AS INTEGER)                  AS injuries,
            CAST(numberOfDeaths AS INTEGER)                    AS deaths,
            manufacturer,
            CAST(parsed_date AS DATE)                          AS date_received
        FROM complaints
        WHERE parsed_date >= DATE '{MIN_DATE}'
          AND parsed_date <= CURRENT_DATE
          AND make IS NOT NULL AND model IS NOT NULL
          AND components IS NOT NULL AND trim(components) <> ''
        """
    ).df()
    recalls = src.execute(
        """
        SELECT
            NHTSACampaignNumber                                AS recall_id,
            Make                                               AS make,
            Model                                              AS model,
            CAST(ModelYear AS INTEGER)                         AS model_year,
            upper(trim(split_part(Component, ':', 1)))         AS component,
            Component                                          AS component_full,
            COALESCE(Summary, '')                              AS summary,
            COALESCE(Consequence, '')                          AS consequence,
            COALESCE(Remedy, '')                               AS remedy,
            Manufacturer                                       AS manufacturer,
            CAST(parsed_date AS DATE)                          AS recall_date
        FROM recalls
        WHERE NHTSACampaignNumber IS NOT NULL
          AND parsed_date IS NOT NULL
        """
    ).df()
    src.close()
    # De-dupe complaints on odi_number (source has a few dupes); keep first.
    complaints = complaints.drop_duplicates(subset=["odi_number"]).reset_index(drop=True)
    if cap_per_model:
        # Fixture mode: keep every model (so eval entities survive) but cap rows per model.
        # Deterministic: sort by date then take the most recent `cap_per_model` per model.
        complaints = (
            complaints.sort_values(["model", "date_received"])
            .groupby("model", group_keys=False)
            .tail(cap_per_model)
            .reset_index(drop=True)
        )
    return complaints, recalls


def _weekly_anomalies(complaints: pd.DataFrame) -> pd.DataFrame:
    """Phase-3: per (make, model, component) weekly counts + trailing rolling z-score."""
    df = complaints.copy()
    df["date_received"] = pd.to_datetime(df["date_received"])
    # Snap to Monday of the week (matches date_trunc('week') in the phase doc).
    df["week"] = df["date_received"].dt.to_period("W-MON").dt.start_time.dt.date
    grp = (
        df.groupby(["make", "model", "component", "week"])
        .size()
        .reset_index(name="complaint_count")
        .sort_values(["make", "model", "component", "week"])
    )
    out_rows = []
    for (make, model, component), g in grp.groupby(["make", "model", "component"]):
        g = g.sort_values("week").reset_index(drop=True)
        counts = g["complaint_count"].astype(float)
        # Trailing window EXCLUDING the current week (shift(1)) so a spike can't hide itself.
        roll = counts.shift(1).rolling(ROLLING_WEEKS, min_periods=MIN_HISTORY)
        mean = roll.mean()
        std = roll.std(ddof=0)
        for i in range(len(g)):
            m, s = mean.iloc[i], std.iloc[i]
            if pd.isna(m) or pd.isna(s):
                continue
            # Noise floor: low-volume series have near-zero std, which turns a jump from
            # 0->2 complaints into an astronomically large z. Flooring std at 1.0 keeps
            # z-scores honest (a real spike still clears z=3 comfortably).
            s_eff = max(s, 1.0)
            z = float((counts.iloc[i] - m) / s_eff)
            out_rows.append(
                {
                    "make": make, "model": model, "component": component,
                    "week": g["week"].iloc[i],
                    "complaint_count": int(counts.iloc[i]),
                    "rolling_mean": round(float(m), 4),
                    "rolling_std": round(float(s), 4),
                    "z_score": round(z, 4),
                }
            )
    return pd.DataFrame(out_rows)


def _clusters(complaints: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Phase-5: TF-IDF over complaint summaries -> KMeans(K=14) -> theme labels."""
    df = complaints[complaints["summary"].str.len() > 0].copy()
    vec = TfidfVectorizer(max_features=2000, stop_words="english", min_df=5, max_df=0.5)
    X = vec.fit_transform(df["summary"])
    km = KMeans(n_clusters=N_CLUSTERS, n_init=10, random_state=42)
    labels = km.fit_predict(X)
    df["cluster_id"] = labels
    terms = np.array(vec.get_feature_names_out())
    centroids = km.cluster_centers_
    cluster_rows = []
    for cid in range(N_CLUSTERS):
        top_idx = centroids[cid].argsort()[::-1][:5]
        top_terms = [terms[j] for j in top_idx]
        size = int((labels == cid).sum())
        cluster_rows.append(
            {
                "cluster_id": cid,
                "theme_label": ", ".join(top_terms[:3]),
                "size": size,
                "top_terms": ", ".join(top_terms),
            }
        )
    assignments = df[["odi_number", "cluster_id"]].copy()
    return pd.DataFrame(cluster_rows), assignments


def _backtest(recalls: pd.DataFrame, anomalies: pd.DataFrame) -> pd.DataFrame:
    """Phase-7 replay: for each recall, earliest qualifying anomaly STRICTLY before the
    recall date (make+model+component match, z >= threshold, within lookback) = a catch."""
    an = anomalies.copy()
    an["week"] = pd.to_datetime(an["week"])
    an = an[an["z_score"] >= BACKTEST_ZSCORE]
    rows = []
    for _, rec in recalls.iterrows():
        rdate = pd.to_datetime(rec["recall_date"])
        if pd.isna(rdate):
            continue
        window_start = rdate - pd.Timedelta(days=BACKTEST_LOOKBACK_DAYS)
        cand = an[
            (an["make"] == rec["make"])
            & (an["model"] == rec["model"])
            & (an["component"] == rec["component"])
            & (an["week"] < rdate)          # STRICTLY before — post-recall surges don't count
            & (an["week"] >= window_start)
        ]
        if len(cand):
            alert = cand.sort_values("week").iloc[0]["week"]
            lead = int((rdate - alert).days)
            rows.append({
                "recall_id": rec["recall_id"], "make": rec["make"], "model": rec["model"],
                "component": rec["component"], "alert_date": alert.date(),
                "recall_date": rdate.date(), "lead_days": lead, "caught": True,
            })
        else:
            rows.append({
                "recall_id": rec["recall_id"], "make": rec["make"], "model": rec["model"],
                "component": rec["component"], "alert_date": None,
                "recall_date": rdate.date(), "lead_days": None, "caught": False,
            })
    return pd.DataFrame(rows)


def build(out_db: str = OUT_DB, cap_per_model: int | None = None) -> None:
    os.makedirs(os.path.dirname(out_db) or ".", exist_ok=True)
    tag = "FIXTURE" if cap_per_model else "G0"
    print(f"[{tag}] loading real NHTSA data from {SRC_DB} ...")
    complaints, recalls = _load_source(cap_per_model)
    print(f"     complaints={len(complaints)}  recalls={len(recalls)}")

    print(f"[{tag}] computing weekly_anomalies (Phase-3 rolling z-score) ...")
    anomalies = _weekly_anomalies(complaints)
    print(f"     weekly_anomalies rows={len(anomalies)}  "
          f"spikes(z>=3)={int((anomalies['z_score'] >= 3).sum())}")

    print(f"[{tag}] computing clusters (Phase-5 TF-IDF + KMeans) ...")
    clusters, assignments = _clusters(complaints)

    print(f"[{tag}] computing backtest_results (Phase-7 replay) ...")
    backtest = _backtest(recalls, anomalies)
    print(f"     recalls caught={int(backtest['caught'].sum())} / {len(backtest)}")

    if os.path.exists(out_db):
        os.remove(out_db)
    con = duckdb.connect(out_db)
    con.register("complaints_df", complaints)
    con.register("recalls_df", recalls)
    con.register("weekly_anomalies_df", anomalies)
    con.register("clusters_df", clusters)
    con.register("cluster_assignments_df", assignments)
    con.register("backtest_results_df", backtest)

    con.execute(
        "CREATE TABLE complaints AS "
        "SELECT * EXCLUDE (date_received), CAST(date_received AS DATE) AS date_received "
        "FROM complaints_df"
    )
    con.execute(
        "CREATE TABLE recalls AS "
        "SELECT * EXCLUDE (recall_date), CAST(recall_date AS DATE) AS recall_date "
        "FROM recalls_df"
    )
    con.execute("CREATE TABLE weekly_anomalies AS SELECT * FROM weekly_anomalies_df")
    con.execute("CREATE TABLE clusters AS SELECT * FROM clusters_df")
    con.execute("CREATE TABLE cluster_assignments AS SELECT * FROM cluster_assignments_df")
    con.execute("CREATE TABLE backtest_results AS SELECT * FROM backtest_results_df")

    print(f"\n[{tag}] SHOW TABLES:")
    for (t,) in con.execute("SHOW TABLES").fetchall():
        n = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        print(f"     {t:24s} {n:>8d} rows")
    das = con.execute("SELECT max(date_received) FROM complaints").fetchone()[0]
    print(f"\n[{tag}] data_as_of (max date_received) = {das}")
    con.close()
    print(f"[{tag}] wrote {out_db}")


def main() -> None:
    build(OUT_DB, cap_per_model=None)


if __name__ == "__main__":
    import sys
    if "--fixture" in sys.argv:
        build("eval/qubot/fixtures/eval.duckdb", cap_per_model=600)
    else:
        main()
