"""Day 4 what-if scenarios

Question: which fix gives the soda line the most extra batches?
Sample: n = 236 batches (38 observed + 198 synthetic), loaded by combined.py.

Idea in 4 lines:
  1. Each fix shrinks only some causes, by a % (best / likely / worst). Sources: A14 v2.
  2. Two fixes on the same cause multiply on what's left (600 -> 300 -> 150), never add.
  3. Same clock time (23014 min) / new average batch time = batches possible.
  4. Check which step has the most downtime left (does the jam move?).
"""
from pathlib import Path
import pandas as pd
from combined import load, split_label, CAUSE_STEP

ROOT = Path(__file__).parent

# ---------- 1. INPUTS (change these numbers only) ----------
# fix: (causes it shrinks, (best, likely, worst) cut)   [Sourced, A14 v2]
FIXES = {
    "Operator training": (["Machine adjustment", "Batch coding error", "Batch change",
                           "Product spill", "Calibration error", "Label switch"], (0.30, 0.20, 0.10)),
    "Inventory reorder": (["Inventory shortage"], (0.63, 0.46, 0.30)),
    "Preventive maintenance": (["Machine failure", "Conveyor belt jam", "Calibration error"], (0.48, 0.30, 0.15)),
    "Faster changeovers": (["Batch change", "Label switch"], (0.48, 0.31, 0.20)),
    "Product sequencing": (["Batch change", "Label switch"], (0.25, 0.17, 0.10)),
}

SCENARIOS = {name: [name] for name in FIXES}   # each fix alone
SCENARIOS["Inventory reorder + Preventive maintenance"] = ["Inventory reorder", "Preventive maintenance"]
SCENARIOS["Operator training + Preventive maintenance"] = ["Operator training", "Preventive maintenance"]
SCENARIOS["Operator training + Inventory reorder"] = ["Operator training", "Inventory reorder"]
SCENARIOS["Training + Inventory + PM"] = ["Operator training", "Inventory reorder", "Preventive maintenance"]
SCENARIOS["All five fixes"] = list(FIXES)

CASES = ["Best", "Likely", "Worst"]

# cost, workload, quality (India figures, see docs/scenarios.md)
TRADEOFFS = {
    "Operator training": ("No fee: in-house for operators; supervisor and above external, cost varies by post", "High at start, then lower", "Better: operating errors -20% in study"),
    "Inventory reorder": ("Medium: holding stock costs 10-35% of its value a year", "Low: daily stock check by PPC and purchase", "Neutral; risk of expired stock"),
    "Preventive maintenance": ("Medium: more maintenance spend, fewer failure costs", "Medium: daily/weekly/monthly PM checklist", "Better: fewer defects"),
    "Faster changeovers": ("Low: Rs 1,500 course per person, tools, SOP", "Medium: practice and checklists", "Risk: rushed changeovers -> calibration errors"),
    "Product sequencing": ("Low: planning only", "Low for line, more for PPC", "Neutral; risk of late orders"),
}

# ---------- 2. DATA ----------
batches, causes, _ = load()
n = len(batches)
days = batches["Day"].nunique()
clock = batches["Cycle min"].sum()          # 23014 min the line actually used
ideal = batches["Min batch time"].to_numpy()  # time per batch if nothing went wrong


def summary(cause_min):
    """Turn cause minutes (one row per batch) into the result numbers."""
    cycle = pd.Series(ideal + cause_min.sum(axis=1).to_numpy())
    possible = clock / cycle.mean()
    by_step = cause_min.sum().groupby(CAUSE_STEP).sum()
    return {
        "Downtime saved min": round(causes.to_numpy().sum() - cause_min.to_numpy().sum()),
        "Downtime left min": round(cause_min.to_numpy().sum()),
        "Mean cycle": round(cycle.mean(), 1),
        "Median cycle": round(cycle.median(), 1),
        "P90 cycle": round(cycle.quantile(0.9), 1),
        "Batches possible": round(possible, 1),
        "Extra batches": round(possible - n, 1),
        "Batches per day": round(possible / days, 1),
        "Top step after": f"{by_step.idxmax()} ({by_step.max():.0f} min)",
    }


# ---------- 3. RUN ----------
rows = [{"Scenario": "As-is", "Case": "-", **summary(causes)}]
for name, fix_list in SCENARIOS.items():
    for i, case in enumerate(CASES):
        left = causes.copy()
        for fix in fix_list:
            cols, cuts = FIXES[fix]
            left[cols] = left[cols] * (1 - cuts[i])     # multiplies on what's left
        rows.append({"Scenario": name, "Case": case, **summary(left)})

out = pd.DataFrame(rows)
out["Label"] = split_label(batches) + "; cut % sourced (A14 v2)"

# ---------- 4. CHECKS ----------
for name in SCENARIOS:
    e = out[out["Scenario"] == name].set_index("Case")["Extra batches"]
    assert e["Best"] >= e["Likely"] >= e["Worst"] >= 0, f"case order broken: {name}"
assert (out["Downtime left min"] <= out.loc[0, "Downtime left min"]).all(), "a fix added downtime"

# ---------- 5. SAVE ----------
out.to_csv(ROOT / "outputs" / "scenarios.csv", index=False)
pd.DataFrame([{"Fix": f, "Cost": c, "Workload": w, "Quality": q, "Label": "India figures / Assumed"}
              for f, (c, w, q) in TRADEOFFS.items()]).to_csv(ROOT / "outputs" / "scenario_tradeoffs.csv", index=False)

print(split_label(batches), f"| clock {clock:.0f} min")
print(out[["Scenario", "Case", "Downtime saved min", "Extra batches", "P90 cycle", "Top step after"]].to_string(index=False))
print("All scenario checks PASS")
