"""engine.py - the maths, as functions (Day 6)

Why: the app needs to re-run the numbers every time a filter or slider moves.
So the maths lives here as functions that take ANY batches/causes tables.
No charts, no Streamlit here: just numbers. (Day 7 tests will check these.)
"""
import pandas as pd
from combined import CAUSE_STEP

# fix: (causes it shrinks, (best, likely, worst) cut)   [Sourced, A14 v2] - same as scenarios.py
FIXES = {
    "Operator training": (["Machine adjustment", "Batch coding error", "Batch change",
                           "Product spill", "Calibration error", "Label switch"], (0.30, 0.20, 0.10)),
    "Inventory reorder": (["Inventory shortage"], (0.63, 0.46, 0.30)),
    "Preventive maintenance": (["Machine failure", "Conveyor belt jam", "Calibration error"], (0.48, 0.30, 0.15)),
    "Faster changeovers": (["Batch change", "Label switch"], (0.48, 0.31, 0.20)),
    "Product sequencing": (["Batch change", "Label switch"], (0.25, 0.17, 0.10)),
}
CASES = ["Best", "Likely", "Worst"]


def apply_fixes(causes, cuts):
    """cuts = {"Operator training": 0.20, ...}. Returns the cause minutes left.
    Two fixes on one cause multiply on what's left (never add)."""
    left = causes.copy().astype(float)
    for fix, cut in cuts.items():
        cols = [c for c in FIXES[fix][0] if c in left.columns]   # skip causes not in this data
        cut = min(max(float(cut), 0.0), 1.0)                     # slider safety: 0 to 100 %
        left[cols] = left[cols] * (1 - cut)
    return left


def summary(batches, cause_min):
    """Result numbers for one set of batches + their cause minutes."""
    n = len(batches)
    if n == 0:
        return None
    days = batches["Day"].nunique()
    clock = batches["Cycle min"].sum()                       # time the line actually used
    cycle = batches["Min batch time"].to_numpy() + cause_min.sum(axis=1).to_numpy()
    cycle = pd.Series(cycle)
    possible = clock / cycle.mean()
    by_step = cause_min.sum().groupby(CAUSE_STEP).sum()
    return {
        "Batches": n,
        "Downtime min": round(cause_min.to_numpy().sum()),
        "Mean cycle": round(cycle.mean(), 1),
        "Median cycle": round(cycle.median(), 1),
        "P90 cycle": round(cycle.quantile(0.9), 1),
        "Extra batches": round(possible - n, 1),
        "Batches per day": round(possible / days, 1),
        "Top step": by_step.idxmax() if by_step.max() > 0 else "-",
        "Top step min": round(by_step.max()),
    }


def idle_cost(minutes, wage_month=22500, crew=1, days_month=26, min_per_day=480):
    """Rs of wages paid while the line stood still (Assumed, A17).
    wage per minute = monthly wage / (26 days x 480 min)."""
    return minutes * wage_month / (days_month * min_per_day) * crew