"""
EDA: 7 essential charts + data summary for the Quality Intelligence Pipeline.
Saves all charts to eda_charts/ folder.
"""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib.dates as mdates
import os
from collections import Counter
import re

os.makedirs("eda_charts", exist_ok=True)
sns.set(style="whitegrid")
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 12

# ── Load data ──
print("=" * 60)
print("EXPLORATORY DATA ANALYSIS — Product Quality Intelligence")
print("=" * 60)

df = pd.read_csv("data/raw/tickets.csv")
df["date"] = pd.to_datetime(df["date"])
df["purchase_date"] = pd.to_datetime(df["purchase_date"])

# ── Basic stats ──
print(f"\n📊 Dataset Shape: {df.shape[0]} rows × {df.shape[1]} columns")
print(f"📅 Date Range: {df['date'].min().date()} → {df['date'].max().date()}")
print(f"🏭 Products: {df['product_name'].nunique()}")
print(f"🔧 Components: {df['component'].nunique()}")
print(f"🌍 Regions: {df['region'].nunique()}")
print(f"❌ Missing Values: {df.isnull().sum().sum()}")
print(f"🔁 Duplicates: {df.duplicated().sum()}")
print(f"\n📈 Numeric Summary:")
print(df[["age_months", "days_to_resolve"]].describe().round(2).to_string())

# ── Chart 1: Severity Distribution ──
print("\n[1/7] Severity Distribution...")
fig, ax = plt.subplots()
colors_sev = {"Low": "#4CAF50", "Medium": "#FF9800", "Critical": "#F44336"}
order = ["Low", "Medium", "Critical"]
counts = df["severity"].value_counts().reindex(order)
bars = ax.bar(order, counts, color=[colors_sev[s] for s in order], edgecolor="black", linewidth=0.5)
for bar, val in zip(bars, counts):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 50, str(val), ha="center", fontweight="bold")
ax.set_title("Ticket Severity Distribution", fontsize=16, fontweight="bold")
ax.set_ylabel("Number of Tickets")
plt.tight_layout()
plt.savefig("eda_charts/1_severity_distribution.png", dpi=150)
plt.close()

# ── Chart 2: Top 10 Failing Products ──
print("[2/7] Top 10 Failing Products...")
fig, ax = plt.subplots()
top_products = df["product_name"].value_counts().head(10)
top_products.sort_values().plot(kind="barh", ax=ax, color="steelblue", edgecolor="black", linewidth=0.5)
for i, (val, name) in enumerate(zip(top_products.sort_values(), top_products.sort_values().index)):
    ax.text(val + 10, i, str(val), va="center", fontweight="bold")
ax.set_title("Top 10 Products by Complaint Volume", fontsize=16, fontweight="bold")
ax.set_xlabel("Number of Tickets")
plt.tight_layout()
plt.savefig("eda_charts/2_top_products.png", dpi=150)
plt.close()

# ── Chart 3: Top 10 Defective Components ──
print("[3/7] Top 10 Defective Components...")
fig, ax = plt.subplots()
top_comp = df["component"].value_counts().head(10)
top_comp.sort_values().plot(kind="barh", ax=ax, color="darkorange", edgecolor="black", linewidth=0.5)
for i, (val, name) in enumerate(zip(top_comp.sort_values(), top_comp.sort_values().index)):
    ax.text(val + 10, i, str(val), va="center", fontweight="bold")
ax.set_title("Top 10 Components by Failure Count", fontsize=16, fontweight="bold")
ax.set_xlabel("Number of Tickets")
plt.tight_layout()
plt.savefig("eda_charts/3_top_components.png", dpi=150)
plt.close()

# ── Chart 4: Daily Ticket Volume (Anomaly preview) ──
print("[4/7] Daily Ticket Volume Trend...")
fig, ax = plt.subplots(figsize=(14, 5))
daily = df.groupby("date").size()
ax.plot(daily.index, daily.values, color="crimson", linewidth=1.2, alpha=0.8)
ax.fill_between(daily.index, daily.values, alpha=0.15, color="crimson")
mean_val = daily.mean()
ax.axhline(y=mean_val, color="blue", linestyle="--", alpha=0.6, label=f"Mean: {mean_val:.0f} tickets/day")
ax.axhline(y=mean_val + 2 * daily.std(), color="red", linestyle="--", alpha=0.4, label=f"Anomaly threshold (μ+2σ)")
ax.set_title("Daily Ticket Volume — Anomaly Detection Preview", fontsize=16, fontweight="bold")
ax.set_ylabel("Tickets per Day")
ax.legend()
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.xaxis.set_major_locator(mdates.MonthLocator())
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("eda_charts/4_daily_volume_trend.png", dpi=150)
plt.close()

# ── Chart 5: Regional Distribution ──
print("[5/7] Regional Distribution...")
fig, ax = plt.subplots()
region_colors = ["#1976D2", "#388E3C", "#F57C00", "#7B1FA2", "#C62828"]
region_counts = df["region"].value_counts()
bars = ax.bar(region_counts.index, region_counts.values, color=region_colors, edgecolor="black", linewidth=0.5)
for bar, val in zip(bars, region_counts.values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 30, str(val), ha="center", fontweight="bold")
ax.set_title("Tickets per Region", fontsize=16, fontweight="bold")
ax.set_ylabel("Number of Tickets")
plt.tight_layout()
plt.savefig("eda_charts/5_regional_distribution.png", dpi=150)
plt.close()

# ── Chart 6: Product × Severity (Stacked) ──
print("[6/7] Product × Severity Heatmap...")
fig, ax = plt.subplots(figsize=(14, 6))
cross = pd.crosstab(df["product_name"], df["severity"])[["Low", "Medium", "Critical"]]
cross.plot(kind="bar", stacked=True, ax=ax, color=["#4CAF50", "#FF9800", "#F44336"], edgecolor="black", linewidth=0.3)
ax.set_title("Severity Breakdown by Product", fontsize=16, fontweight="bold")
ax.set_ylabel("Number of Tickets")
ax.set_xlabel("")
plt.xticks(rotation=45, ha="right")
ax.legend(title="Severity")
plt.tight_layout()
plt.savefig("eda_charts/6_product_severity.png", dpi=150)
plt.close()

# ── Chart 7: Description Length Distribution ──
print("[7/7] Description Length Distribution...")
df["desc_len"] = df["description"].str.len()
fig, ax = plt.subplots()
ax.hist(df["desc_len"], bins=30, color="mediumpurple", edgecolor="black", linewidth=0.5, alpha=0.8)
ax.axvline(df["desc_len"].mean(), color="red", linestyle="--", label=f"Mean: {df['desc_len'].mean():.0f} chars")
ax.set_title("Complaint Description Length Distribution", fontsize=16, fontweight="bold")
ax.set_xlabel("Character Count")
ax.set_ylabel("Frequency")
ax.legend()
plt.tight_layout()
plt.savefig("eda_charts/7_description_length.png", dpi=150)
plt.close()

# ── Key Findings Summary ──
print("\n" + "=" * 60)
print("KEY EDA FINDINGS")
print("=" * 60)
print(f"• Most complained product: {df['product_name'].value_counts().index[0]} ({df['product_name'].value_counts().values[0]} tickets)")
print(f"• Most failing component: {df['component'].value_counts().index[0]} ({df['component'].value_counts().values[0]} tickets)")
print(f"• Region with most issues: {df['region'].value_counts().index[0]} ({df['region'].value_counts().values[0]} tickets)")
print(f"• Critical tickets: {(df['severity']=='Critical').sum()} ({(df['severity']=='Critical').mean()*100:.1f}%)")
print(f"• Anomaly pattern tickets: {df['is_anomaly_pattern'].sum()} ({df['is_anomaly_pattern'].mean()*100:.1f}%)")
print(f"• Avg description length: {df['desc_len'].mean():.0f} chars")
print(f"• Avg days to resolve: {df['days_to_resolve'].mean():.1f} days")
print(f"\n✅ All 7 charts saved to eda_charts/")
