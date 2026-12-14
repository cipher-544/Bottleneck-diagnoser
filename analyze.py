import pandas as pd

# ---------- 1. LOAD (files use | between values, not commas) ----------
batches = pd.read_csv("data/line-productivity.csv", sep="|")
products = pd.read_csv("data/products.csv", sep="|")
factors = pd.read_csv("data/downtime-factors.csv", sep="|")

# The downtime file has 2 messy header rows, so we skip them and name the columns ourselves
downtime = pd.read_csv(
    "data/line-downtime.csv", sep="|", skiprows=2, header=None,
    names=["Batch"] + list(range(1, 13)),
)
downtime = downtime.fillna(0)  # empty cell = 0 minutes lost

# ---------- 2. HOW LONG DID EACH BATCH REALLY TAKE? ----------
# Some End Time cells carry a stray date ("1900-01-01 01:05:00"), so keep only the clock part
start_clock = batches["Start Time"].astype(str).str.split().str[-1]
end_clock = batches["End Time"].astype(str).str.split().str[-1]
start = pd.to_datetime(batches["Date"].astype(str) + " " + start_clock)
end = pd.to_datetime(batches["Date"].astype(str) + " " + end_clock)
end[end < start] += pd.Timedelta(days=1)  # batch that ran past midnight
batches["Actual min"] = (end - start).dt.total_seconds() / 60

# ---------- 3. MERGE: bring in each product's minimum time ----------
batches = batches.merge(products, on="Product")
batches["Wasted min"] = batches["Actual min"] - batches["Min batch time"]

efficiency = batches["Min batch time"].sum() / batches["Actual min"].sum() * 100
print("=" * 50)
print(f"Batches: {len(batches)}")
print(f"Line efficiency: {efficiency:.1f}%  (100% = zero time wasted)")
print(f"Total time wasted: {batches['Wasted min'].sum():.0f} minutes")

# ---------- 4. WHICH CAUSE WASTES THE MOST TIME? (Pareto) ----------
long = downtime.melt(id_vars="Batch", var_name="Factor", value_name="Minutes")
long = long.merge(factors, on="Factor")
by_cause = long.groupby("Description")["Minutes"].sum().sort_values(ascending=False)
by_cause = by_cause[by_cause > 0]
share = by_cause / by_cause.sum() * 100
print("=" * 50)
print("DOWNTIME BY CAUSE (biggest first):")
for cause, mins in by_cause.items():
    print(f"  {cause:<22} {mins:>5.0f} min  ({share[cause]:.1f}%)")

# ---------- 5. WHICH OPERATOR LOSES THE MOST TIME? ----------
long = long.merge(batches[["Batch", "Operator"]], on="Batch")
by_op = long.groupby("Operator")["Minutes"].sum().sort_values(ascending=False)
print("=" * 50)
print("DOWNTIME BY OPERATOR:")
print(by_op.to_string())

# ---------- 6. OPERATOR ERROR vs MACHINE/OTHER ----------
by_type = long.groupby("Operator Error")["Minutes"].sum()
print("=" * 50)
print("OPERATOR ERROR? (Yes = people, No = machine/other):")
print(by_type.to_string())