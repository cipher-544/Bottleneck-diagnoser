"""
DAY 2: Metrics and checks
Run from the repo root:  python metrics.py
Reads raw/ (never edits it), writes cleaned/ and outputs/.
"""
from pathlib import Path
import pandas as pd

Path("cleaned").mkdir(exist_ok=True)
Path("outputs").mkdir(exist_ok=True)

# ---------- 1. LOAD raw files ----------
batches = pd.read_csv("raw/line_productivity.csv")
products = pd.read_csv("raw/products.csv")
factors = pd.read_csv("raw/downtime_factors.csv")
downtime = pd.read_csv("raw/line_downtime.csv", skiprows=2, header=None,
                       names=["Batch"] + list(range(1, 13))).fillna(0)

# ---------- 2. CLEAN: real start and end time of every batch ----------
day = batches["Date"].astype(str).str[:10]
start_clock = batches["Start Time"].astype(str).str.split().str[-1]
end_clock = batches["End Time"].astype(str).str.split().str[-1]
batches["Start"] = pd.to_datetime(day + " " + start_clock)
batches["End"] = pd.to_datetime(day + " " + end_clock)
batches.loc[batches["End"] < batches["Start"], "End"] += pd.Timedelta(days=1)

# ---------- 3. THE 3 TIMES for each batch (all in minutes) ----------
batches = batches.merge(products, on="Product")
batches["Cycle min"] = (batches["End"] - batches["Start"]).dt.total_seconds() / 60
batches["Processing min"] = batches["Min batch time"]
batches["Waiting min"] = batches["Cycle min"] - batches["Processing min"]

# Downtime per batch, total and people-error part
long = downtime.melt(id_vars="Batch", var_name="Factor", value_name="Minutes")
long = long.merge(factors, on="Factor")
per_batch = long.groupby("Batch")["Minutes"].sum().rename("Downtime min")
people = (long[long["Operator Error"] == "Yes"]
          .groupby("Batch")["Minutes"].sum().rename("Operator error min"))
batches = batches.merge(per_batch, on="Batch", how="left")
batches = batches.merge(people, on="Batch", how="left").fillna({"Operator error min": 0})

batches["Had delay"] = batches["Downtime min"] > 0
batches["Had rework"] = batches["Operator error min"] > 0
batches["Hour"] = batches["Start"].dt.hour
batches["Shift"] = pd.cut(batches["Hour"], bins=[-1, 13, 17, 23],
                          labels=["Morning (<14h)", "Afternoon (14-17h)", "Evening (18h+)"])
batches["Day"] = batches["Start"].dt.date

batches.to_csv("cleaned/batches_clean.csv", index=False)

# ---------- 4. VALIDATION CHECKS (shout if data is wrong) ----------
checks = []
def check(name, ok):
    checks.append((name, "PASS" if ok else "FAIL"))

n = len(batches)
check("38 batches loaded", n == 38)
check("Every batch ID is unique", batches["Batch"].is_unique)
check("End is after Start for every batch", (batches["End"] > batches["Start"]).all())
check("No batch longer than 24 hours", (batches["Cycle min"] < 24 * 60).all())
check("Waiting time never negative", (batches["Waiting min"] >= 0).all())
check("Every batch has a downtime row", batches["Downtime min"].notna().all())
check("Waiting = logged downtime for EVERY batch",
      (batches["Waiting min"] - batches["Downtime min"]).abs().max() < 0.01)
check("Total wasted 1388 = total downtime",
      round(batches["Waiting min"].sum()) == round(long["Minutes"].sum()) == 1388)

with open("outputs/validation_report.txt", "w") as f:
    for name, result in checks:
        line = f"[{result}] {name}"
        print(line)
        f.write(line + "\n")

# ---------- 5. METRICS: mean, median, P90 (all OBSERVED) ----------
def summary(col):
    s = batches[col]
    return {"Metric": col, "n": len(s), "Mean": round(s.mean(), 1),
            "Median": round(s.median(), 1), "P90": round(s.quantile(0.9), 1),
            "Label": "Observed"}

table = pd.DataFrame([summary("Cycle min"), summary("Processing min"),
                      summary("Waiting min")])
days = batches["Day"].nunique()
extra = pd.DataFrame([
    {"Metric": "Throughput (batches/day)", "n": n, "Mean": round(n / days, 1),
     "Median": round(batches.groupby("Day").size().median(), 1), "P90": None,
     "Label": "Observed"},
    {"Metric": "Delay frequency (% batches with a stop)", "n": n,
     "Mean": round(batches["Had delay"].mean() * 100, 1), "Median": None,
     "P90": None, "Label": "Observed"},
    {"Metric": "Rework rate (% batches with operator error)", "n": n,
     "Mean": round(batches["Had rework"].mean() * 100, 1), "Median": None,
     "P90": None, "Label": "Observed"},
])
table = pd.concat([table, extra], ignore_index=True)
table.to_csv("outputs/metrics_summary.csv", index=False)
print("\n" + table.to_string(index=False))

# ---------- 6. SPLITS: same numbers by group, with n ----------
def split(by):
    g = batches.groupby(by, observed=True)
    out = pd.DataFrame({
        "n": g.size(),
        "Median cycle": g["Cycle min"].median(),
        "P90 cycle": g["Cycle min"].quantile(0.9).round(1),
        "Median waiting": g["Waiting min"].median(),
        "Waiting per batch": g["Waiting min"].mean().round(1),
        "Delay %": (g["Had delay"].mean() * 100).round(0),
    })
    out.to_csv(f"outputs/split_by_{by.lower()}.csv")
    print(f"\nBY {by.upper()}:\n{out.to_string()}")

for by in ["Product", "Operator", "Shift", "Day"]:
    split(by)