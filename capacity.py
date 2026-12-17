"""Day 3 capacity check: how many batches the line COULD make in the same time.

Same clock time as the real run (sum of cycle times). If a step's downtime
were removed, each batch would take less time, so more batches fit.
Real downtime minutes are OBSERVED. Cause -> step mapping is ASSUMED (A8).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
batches = pd.read_csv(ROOT / "cleaned" / "batches_clean.csv")
pareto = pd.read_csv(ROOT / "outputs" / "pareto.csv")

# Same mapping as generate_synthetic.py (A8)
CAUSE_STEP = {
    "Emergency stop": "Filling and capping",
    "Batch change": "Syrup mixing",
    "Labeling error": "Labeling and coding",
    "Inventory shortage": "Syrup mixing",
    "Product spill": "Filling and capping",
    "Machine adjustment": "Filling and capping",
    "Machine failure": "Filling and capping",
    "Batch coding error": "Labeling and coding",
    "Conveyor belt jam": "Packing",
    "Calibration error": "Filling and capping",
    "Label switch": "Labeling and coding",
    "Other": "Packing",
}

n = len(batches)
total_time = batches["Cycle min"].sum()          # clock time the line actually used
min_time = batches["Min batch time"].sum()       # time if nothing went wrong
downtime = batches["Downtime min"].sum()
assert total_time == min_time + downtime, "cycle != min time + downtime"

pareto["Step"] = pareto["Description"].map(CAUSE_STEP)
by_step = pareto.groupby("Step")["Minutes"].sum().sort_values(ascending=False)


def batches_possible(removed_min):
    """Batches that fit in the same total_time if removed_min of downtime vanished."""
    time_per_batch = (total_time - removed_min) / n
    return total_time / time_per_batch


rows = [{"Scenario": "Real (as-is)", "Downtime removed min": 0,
         "Batches possible": n, "Extra batches": 0.0}]
for step, mins in by_step.items():
    b = batches_possible(mins)
    rows.append({"Scenario": f"Remove {step} downtime", "Downtime removed min": mins,
                 "Batches possible": round(b, 1), "Extra batches": round(b - n, 1)})
b = batches_possible(downtime)
rows.append({"Scenario": "Remove ALL downtime", "Downtime removed min": downtime,
             "Batches possible": round(b, 1), "Extra batches": round(b - n, 1)})

out = pd.DataFrame(rows)
out.to_csv(ROOT / "outputs" / "capacity_check.csv", index=False)
print(f"n = {n} batches, clock time {total_time:.0f} min "
      f"= min time {min_time:.0f} + downtime {downtime:.0f}")
print(out.to_string(index=False))