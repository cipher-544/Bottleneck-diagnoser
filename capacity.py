"""Day 3 capacity check: how many batches the line COULD make in the same time.

Full sample: 38 observed + 198 synthetic batches (combined.py).
Same clock time as the real run (sum of cycle times). If a step's downtime
were removed, each batch would take less time, so more batches fit.
Downtime minutes: observed + synthetic (copied from real). Cause -> step mapping is ASSUMED (A8).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
from combined import load, split_label, CAUSE_STEP   # mapping A8 lives in combined.py
batches, causes, _ = load()       # 38 observed + 198 synthetic
pareto = pd.read_csv(ROOT / "outputs" / "pareto.csv")   # run pareto.py first

n = len(batches)
total_time = batches["Cycle min"].sum()          # clock time the line actually used
min_time = batches["Min batch time"].sum()       # time if nothing went wrong
downtime = batches["Downtime min"].sum()
assert abs(total_time - (min_time + downtime)) < 0.01, "cycle != min time + downtime"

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
print(f"{split_label(batches)}, clock time {total_time:.0f} min "
      f"= min time {min_time:.0f} + downtime {downtime:.0f}")
print(out.to_string(index=False))
