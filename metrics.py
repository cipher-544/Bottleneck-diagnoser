"""
DAY 2: Metrics and checks
Run from the repo root:  python metrics.py
Reads raw/ (never edits it), cleans + checks the 38 real batches into cleaned/,
then reports metrics on the full sample (38 observed + 198 synthetic) via combined.py.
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
end_raw = batches["End Time"].astype(str)
end_clock = end_raw.str.split().str[-1]
batches["Start"] = pd.to_datetime(day + " " + start_clock)
batches["End"] = pd.to_datetime(day + " " + end_clock)

# Excel marks "next day" with a fake date: 1900-01-01 = +1 day, 1900-01-02 = +2
marker = end_raw.str.extract(r"^(1900-\d\d-\d\d)")[0]
extra_days = (pd.to_datetime(marker) - pd.Timestamp("1899-12-31")).dt.days
no_marker_wrap = marker.isna() & (batches["End"] < batches["Start"])
extra_days = extra_days.fillna(0) + no_marker_wrap.astype(int)
batches["End"] = batches["End"] + pd.to_timedelta(extra_days, unit="D")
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

# Chain check: one line, so each batch must end before the next one starts
ordered = batches.sort_values("Start")
next_start = ordered["Start"].shift(-1)  # start time of the next batch
check("Each batch ends before the next starts (no overlap)",
      ((ordered["End"] <= next_start) | next_start.isna()).all())

with open("outputs/validation_report.txt", "w") as f:
    for name, result in checks:
        line = f"[{result}] {name}"
        print(line)
        f.write(line + "\n")

# ---------- 5. METRICS on the FULL sample (38 observed + 198 synthetic) ----------
# Cleaning and checks above are for the 38 REAL batches (they come from raw/).
# From here on we use combined.py, so every number covers all 236 batches.
from combined import load, split_label
batches, _, _ = load()
n = len(batches)
LABEL = "Combined (38 observed + 198 synthetic)"
print(f"\nMETRICS: {split_label(batches)}")

def summary(col):
    s = batches[col]
    return {"Metric": col, "n": len(s), "Mean": round(s.mean(), 1),
            "Median": round(s.median(), 1), "P90": round(s.quantile(0.9), 1),
            "Label": LABEL}

table = pd.DataFrame([summary("Cycle min"), summary("Processing min"),
                      summary("Waiting min")])
days = batches["Day"].nunique()
eff = batches["Min batch time"].sum() / batches["Cycle min"].sum() * 100
extra = pd.DataFrame([
    {"Metric": "Throughput (batches/day)", "n": days, "Mean": round(n / days, 1),
     "Median": round(batches.groupby("Day").size().median(), 1), "P90": "n/a",
     "Label": LABEL},
    {"Metric": "Delay frequency (% batches with a stop)", "n": n,
     "Mean": round(batches["Had delay"].mean() * 100, 1), "Median": "n/a",
     "P90": "n/a", "Label": LABEL},
    {"Metric": "Rework rate (% batches with operator error)", "n": n,
     "Mean": round(batches["Had rework"].mean() * 100, 1), "Median": "n/a",
     "P90": "n/a", "Label": LABEL},
    {"Metric": "Line efficiency (% min batch time / clock time)", "n": n,
     "Mean": round(eff, 1), "Median": "n/a", "P90": "n/a", "Label": LABEL},
])
table = pd.concat([table, extra], ignore_index=True)
table.to_csv("outputs/metrics_summary.csv", index=False)
print("\n" + table.to_string(index=False))

# ---------- 6. SPLITS: same numbers by group, with n ----------
def split(by):
    g = batches.groupby(by, observed=True)
    out = pd.DataFrame({
        "n": g.size(),
        "Observed n": g["Data type"].apply(lambda s: (s == "observed").sum()),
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
