"""Day 4 what-if scenarios: which fix gives the line the most extra batches?

Sample: combined n = 236 (38 observed + 198 synthetic) via combined.py.
How it works:
  1. Each fix touches only some causes (FIXES below).
  2. Each fix cuts those causes' minutes by a % (best / likely / worst).
     These % are ASSUMPTIONS (A14), to confirm with the mentor, not results.
  3. When two fixes touch the same cause, they multiply on what's left,
     never add (600 min, cut 50% then 50% -> 150 left, not 0).
  4. Same clock time as the real run; shorter batches -> more batches fit
     (same method as capacity.py).
  5. Downstream check: which step has the most downtime left after the fix.
"""
from pathlib import Path
import pandas as pd

from combined import load, split_label, CAUSE_STEP

ROOT = Path(__file__).parent
CASES = ["Best", "Likely", "Worst"]

# fix -> causes it touches, and % cut for (best, likely, worst)  [ASSUMED, A14]
FIXES = {
    "Operator training": {
        "causes": ["Machine adjustment", "Batch coding error", "Batch change",
                   "Product spill", "Calibration error", "Label switch"],   # Operator Error = Yes
        "cut": (0.40, 0.25, 0.10)},
    "Inventory reorder": {
        "causes": ["Inventory shortage"],
        "cut": (0.70, 0.50, 0.30)},
    "Preventive maintenance": {
        "causes": ["Machine failure", "Conveyor belt jam", "Calibration error"],
        "cut": (0.50, 0.30, 0.15)},
    "Faster changeovers": {
        "causes": ["Batch change", "Label switch"],
        "cut": (0.60, 0.40, 0.20)},
    "Product sequencing": {
        "causes": ["Batch change", "Label switch"],
        "cut": (0.50, 0.30, 0.10)},
}

SCENARIOS = {name: [name] for name in FIXES}            # each fix alone
SCENARIOS["Inventory reorder + Preventive maintenance"] = ["Inventory reorder", "Preventive maintenance"]
SCENARIOS["Operator training + Preventive maintenance"] = ["Operator training", "Preventive maintenance"]
SCENARIOS["All five fixes"] = list(FIXES)

# trade-offs (qualitative, ASSUMED) - cost, workload, quality
TRADEOFFS = {
    "Operator training": ("Medium: trainer time, line stops for sessions", "High at start, then lower", "Better: fewer spills and coding errors"),
    "Inventory reorder": ("Medium: cash tied up in safety stock", "Low: daily stock check by PPC and purchase", "Neutral; risk of expired stock if overstocked"),
    "Preventive maintenance": ("Medium: planned stops, spare parts", "Medium: daily/weekly/monthly PM checklist", "Better: fewer faulty fills"),
    "Faster changeovers": ("Low to medium: tools, kits, SOP", "Medium: practice and checklists", "Risk: rushed changeovers -> calibration errors"),
    "Product sequencing": ("Low: planning only", "Low for line, more for PPC", "Neutral; risk of late orders if batches wait"),
}

batches, causes, factors = load()
n = len(batches)
total_time = batches["Cycle min"].sum()
min_time = batches["Min batch time"].sum()
downtime_before = causes.to_numpy().sum()
step_of = {c: CAUSE_STEP[c] for c in causes.columns}


def top_step(cause_minutes):
    """Step with the most downtime left, and its minutes."""
    by_step = cause_minutes.sum().groupby(step_of).sum().sort_values(ascending=False)
    return by_step.index[0], by_step.iloc[0]


def run(fix_list, case_i):
    left = causes.copy()
    for fix in fix_list:
        keep = 1 - FIXES[fix]["cut"][case_i]
        cols = [c for c in FIXES[fix]["causes"] if c in left.columns]
        left[cols] = left[cols] * keep               # multiplies on what's left
    new_down = left.sum(axis=1).to_numpy()
    new_cycle = batches["Min batch time"].to_numpy() + new_down
    possible = total_time / new_cycle.mean()
    step, step_min = top_step(left)
    saved = downtime_before - new_down.sum()
    return {
        "Downtime saved min": round(saved),
        "Downtime left min": round(new_down.sum()),
        "Mean cycle": round(new_cycle.mean(), 1),
        "Median cycle": round(float(pd.Series(new_cycle).median()), 1),
        "P90 cycle": round(float(pd.Series(new_cycle).quantile(0.9)), 1),
        "Batches possible": round(possible, 1),
        "Extra batches": round(possible - n, 1),
        "Batches per day": round(possible / batches["Day"].nunique(), 1),
        "Top step after": f"{step} ({step_min:.0f} min)",
    }


rows = []
base_step, base_min = top_step(causes)
c0 = batches["Cycle min"]
rows.append({"Scenario": "As-is", "Case": "-", "Downtime saved min": 0,
             "Downtime left min": round(downtime_before), "Mean cycle": round(c0.mean(), 1),
             "Median cycle": c0.median(), "P90 cycle": c0.quantile(0.9),
             "Batches possible": n, "Extra batches": 0.0,
             "Batches per day": round(n / batches["Day"].nunique(), 1),
             "Top step after": f"{base_step} ({base_min:.0f} min)"})
for name, fix_list in SCENARIOS.items():
    for i, case in enumerate(CASES):
        rows.append({"Scenario": name, "Case": case, **run(fix_list, i)})

out = pd.DataFrame(rows)
out["Label"] = "Combined " + split_label(batches) + "; cut % assumed (A14)"

# ---- checks ----
for name in SCENARIOS:
    e = out[out["Scenario"] == name].set_index("Case")["Extra batches"]
    assert e["Best"] >= e["Likely"] >= e["Worst"] >= 0, f"case order broken for {name}"
assert (out["Downtime left min"] <= round(downtime_before)).all(), "a fix added downtime"
assert abs(total_time - (min_time + downtime_before)) < 0.01, "cycle != min time + downtime"

out.to_csv(ROOT / "outputs" / "scenarios.csv", index=False)
pd.DataFrame([{"Fix": f, "Cost": t[0], "Workload": t[1], "Quality": t[2],
               "Label": "Assumed (qualitative)"} for f, t in TRADEOFFS.items()]
             ).to_csv(ROOT / "outputs" / "scenario_tradeoffs.csv", index=False)

print(split_label(batches), f"| clock {total_time:.0f} min, downtime {downtime_before:.0f} min")
print(out.drop(columns="Label").to_string(index=False))
print("All scenario checks PASS")