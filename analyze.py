import pandas as pd

# ---------- 1. LOAD (run get_data.py first) ----------
batches = pd.read_csv("raw/line_productivity.csv")
products = pd.read_csv("raw/products.csv")
factors = pd.read_csv("raw/downtime_factors.csv")

# Downtime sheet has a 2-row header, so skip both and name the columns ourselves
downtime = pd.read_csv("raw/line_downtime.csv", skiprows=2, header=None,
                       names=["Batch"] + list(range(1, 13)))
downtime = downtime.fillna(0)  # empty cell = 0 minutes lost

# ---------- 2. HOW LONG DID EACH BATCH REALLY TAKE? ----------
day = batches["Date"].astype(str).str[:10]
start_clock = batches["Start Time"].astype(str).str.split().str[-1]
end_clock = batches["End Time"].astype(str).str.split().str[-1]  # drops stray "1900-01-01"
start = pd.to_datetime(day + " " + start_clock)
end = pd.to_datetime(day + " " + end_clock)
end[end < start] += pd.Timedelta(days=1)  # batch ran past midnight
batches["Actual min"] = (end - start).dt.total_seconds() / 60

# ---------- 3. MERGE in each product's minimum time ----------
batches = batches.merge(products, on="Product")
batches["Wasted min"] = batches["Actual min"] - batches["Min batch time"]

n = len(batches)
efficiency = batches["Min batch time"].sum() / batches["Actual min"].sum() * 100
print("=" * 50)
print(f"Batches: {n}")
print(f"Line efficiency: {efficiency:.1f}%  (n = {n} batches)")
print(f"Total time wasted: {batches['Wasted min'].sum():.0f} minutes")

# ---------- 4. WHICH CAUSE WASTES THE MOST TIME? (Pareto) ----------
long = downtime.melt(id_vars="Batch", var_name="Factor", value_name="Minutes")
long = long.merge(factors, on="Factor")
by_cause = long.groupby("Description")["Minutes"].sum().sort_values(ascending=False)
by_cause = by_cause[by_cause > 0]
share = by_cause / by_cause.sum() * 100
print("=" * 50)
print(f"DOWNTIME BY CAUSE (n = {n} batches):")
for cause, mins in by_cause.items():
    print(f"  {cause:<22} {mins:>5.0f} min  ({share[cause]:.1f}%)")

# ---------- 5. CHECK: do the two totals agree? ----------
print("=" * 50)
if round(by_cause.sum()) == round(batches["Wasted min"].sum()):
    print(f"CHECK PASSED: downtime {by_cause.sum():.0f} = wasted {batches['Wasted min'].sum():.0f} min")
else:
    print(f"CHECK FAILED: downtime {by_cause.sum():.0f} vs wasted {batches['Wasted min'].sum():.0f}")

# ---------- 6. BY OPERATOR (fair: per batch) ----------
long = long.merge(batches[["Batch", "Operator"]], on="Batch")
op = long.groupby("Operator")["Minutes"].sum().to_frame("Downtime min")
op["Batches"] = batches.groupby("Operator").size()
op["Per batch"] = (op["Downtime min"] / op["Batches"]).round(1)
print("=" * 50)
print("DOWNTIME BY OPERATOR:")
print(op.sort_values("Per batch", ascending=False).to_string())

# ---------- 7. OPERATOR ERROR vs MACHINE/OTHER ----------
print("=" * 50)
print("OPERATOR ERROR? (Yes = people, No = machine/other):")
print(long.groupby("Operator Error")["Minutes"].sum().to_string())