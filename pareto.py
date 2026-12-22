"""
DAY 3: Pareto chart of downtime causes
Run from the repo root:  python pareto.py
Uses the full sample from combined.py (38 observed + 198 synthetic),
writes outputs/pareto.csv and outputs/pareto.png
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save to file, no pop-up window
import matplotlib.pyplot as plt

Path("outputs").mkdir(exist_ok=True)

# ---------- 1. LOAD full sample (38 observed + 198 synthetic) ----------
from combined import load, split_label
batches, causes, factors = load()
n_batches = len(batches)
LABEL = split_label(batches)

# ---------- 2. TOTAL MINUTES PER CAUSE ----------
op_tag = factors.set_index("Description")["Operator Error"]
pareto = pd.DataFrame({"Description": causes.columns,
                       "Operator Error": op_tag.reindex(causes.columns).values,
                       "Minutes": causes.sum().values,
                       "Batches hit": (causes > 0).sum().values,
                       "Observed min": causes.loc[batches.loc[batches["Data type"] == "observed", "Batch"]].sum().values})
pareto = pareto.sort_values("Minutes", ascending=False)
total = pareto["Minutes"].sum()
pareto["Share %"] = (pareto["Minutes"] / total * 100).round(1)
pareto["Cumulative %"] = (pareto["Minutes"].cumsum() / total * 100).round(1)
pareto = pareto[["Description", "Operator Error", "Minutes", "Share %", "Cumulative %",
                 "Batches hit", "Observed min"]]
pareto.to_csv("outputs/pareto.csv", index=False)
print(pareto.to_string(index=False))
print(f"\nTotal downtime: {total:.0f} min ({LABEL})")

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

ax.set_title(f"Downtime by cause: {total:.0f} min, {LABEL}")
fig.tight_layout()
fig.savefig("outputs/pareto.png", dpi=150)
print("Saved outputs/pareto.png")
