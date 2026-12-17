"""
DAY 3: Pareto chart of downtime causes
Run from the repo root:  python pareto.py
Reads raw/ (never edits it), writes outputs/pareto.csv and outputs/pareto.png
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save to file, no pop-up window
import matplotlib.pyplot as plt

Path("outputs").mkdir(exist_ok=True)

# ---------- 1. LOAD ----------
factors = pd.read_csv("raw/downtime_factors.csv")
downtime = pd.read_csv("raw/line_downtime.csv", skiprows=2, header=None,
                       names=["Batch"] + list(range(1, 13))).fillna(0)
n_batches = len(downtime)

# ---------- 2. TOTAL MINUTES PER CAUSE ----------
long = downtime.melt(id_vars="Batch", var_name="Factor", value_name="Minutes")
long = long.merge(factors, on="Factor")
pareto = (long.groupby(["Description", "Operator Error"])["Minutes"].sum()
          .reset_index()
          .sort_values("Minutes", ascending=False))
pareto = pareto[pareto["Minutes"] > 0]            # drop causes that never happened
total = pareto["Minutes"].sum()
pareto["Share %"] = (pareto["Minutes"] / total * 100).round(1)
pareto["Cumulative %"] = (pareto["Minutes"].cumsum() / total * 100).round(1)
pareto["Batches hit"] = pareto["Description"].map(
    long[long["Minutes"] > 0].groupby("Description")["Batch"].nunique())
pareto.to_csv("outputs/pareto.csv", index=False)
print(pareto.to_string(index=False))
print(f"\nTotal downtime: {total:.0f} min (n = {n_batches} batches)")

# ---------- 3. CHART: bars = minutes, line = cumulative % ----------
fig, ax = plt.subplots(figsize=(11, 6))
ax.bar(pareto["Description"], pareto["Minutes"], color="#4C72B0")
ax.set_ylabel("Downtime (minutes)")
ax.tick_params(axis="x", rotation=45)
plt.setp(ax.get_xticklabels(), ha="right")

ax2 = ax.twinx()  # second y-axis on the right, for the %
ax2.plot(pareto["Description"], pareto["Cumulative %"], color="#C44E52", marker="o")
ax2.axhline(80, color="grey", linestyle="--", linewidth=1)
ax2.text(len(pareto) - 1, 81, "80%", ha="right", color="grey")
ax2.set_ylim(0, 105)
ax2.set_ylabel("Cumulative % of downtime")

ax.set_title(f"Downtime by cause: {total:.0f} min over n = {n_batches} batches (observed)")
fig.tight_layout()
fig.savefig("outputs/pareto.png", dpi=150)
print("Saved outputs/pareto.png")