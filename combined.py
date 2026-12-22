"""
combined.py - ONE place that builds the full sample used by every Day 2+ script.
Sample = 38 OBSERVED batches + 198 SYNTHETIC batches = 236 (Aug 29 to Sep 28 2024).
Import it, don't run it:   from combined import load
Every row keeps a "Data type" column (observed / synthetic) so the split is always visible.
Synthetic batches copy the downtime of one real "donor" batch (see generate_synthetic.py),
so their cause minutes are the donor's minutes from raw/line_downtime.csv.
Remember: synthetic adds precision, not new truth.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent

# Which step each downtime cause happens in (ASSUMED, A8) - same as generate_synthetic.py
CAUSE_STEP = {
    "Emergency stop": "Filling and capping", "Batch change": "Syrup mixing",
    "Labeling error": "Labeling and coding", "Inventory shortage": "Syrup mixing",
    "Product spill": "Filling and capping", "Machine adjustment": "Filling and capping",
    "Machine failure": "Filling and capping", "Batch coding error": "Labeling and coding",
    "Conveyor belt jam": "Packing", "Calibration error": "Filling and capping",
    "Label switch": "Labeling and coding", "Other": "Packing",
}
STEPS = ["Filling and capping", "Syrup mixing", "Labeling and coding", "Packing"]


def load():
    """Returns (batches, causes, factors)
    batches: one row per batch (236), with Data type
    causes : one row per batch, one column per cause, minutes lost
    factors: cause list with the Operator Error tag
    """
    factors = pd.read_csv(ROOT / "raw" / "downtime_factors.csv")
    name = dict(zip(factors["Factor"], factors["Description"]))
    raw = (pd.read_csv(ROOT / "raw" / "line_downtime.csv", skiprows=2, header=None,
                       names=["Batch"] + list(range(1, 13)))
           .fillna(0).rename(columns=name).set_index("Batch"))

    real = pd.read_csv(ROOT / "cleaned" / "batches_clean.csv")
    syn_file = ROOT / "synthetic" / "batches_synthetic.csv"
    if not syn_file.exists():
        raise SystemExit("synthetic/ missing: run python generate_synthetic.py first")
    syn = pd.read_csv(syn_file)

    # same columns for both, so they stack into one table
    real = real.assign(**{"Data type": "observed"})
    syn = syn.rename(columns={"Category": "Size"})
    syn["Start"] = pd.to_datetime(syn["Start"])
    syn["Hour"] = syn["Start"].dt.hour
    syn["Shift"] = pd.cut(syn["Hour"], bins=[-1, 13, 17, 23],
                          labels=["Morning (<14h)", "Afternoon (14-17h)", "Evening (18h+)"]).astype(str)
    syn["Processing min"] = syn["Min batch time"]
    syn["Waiting min"] = syn["Cycle min"] - syn["Min batch time"]   # = downtime, same as real
    syn["Had delay"] = syn["Downtime min"] > 0
    syn["Had rework"] = syn["Operator error min"] > 0
    cols = ["Batch", "Data type", "Day", "Product", "Size", "Operator", "Shift",
            "Min batch time", "Cycle min", "Processing min", "Waiting min",
            "Downtime min", "Operator error min", "Had delay", "Had rework"]
    batches = pd.concat([real[cols], syn[cols]], ignore_index=True)
    batches["Day"] = pd.to_datetime(batches["Day"]).dt.date.astype(str)

    syn_causes = raw.loc[syn["Copied from real batch"]].set_axis(syn["Batch"])
    causes = pd.concat([raw.loc[real["Batch"]], syn_causes])
    causes = causes.loc[:, causes.sum() > 0]          # drop causes that never happened

    assert len(batches) == len(causes) == 236, "expected 38 + 198 = 236 batches"
    assert abs(causes.to_numpy().sum() - batches["Downtime min"].sum()) < 0.01, \
        "cause minutes must equal downtime minutes"
    return batches, causes, factors


def split_label(batches):
    """'n = 236 (38 observed + 198 synthetic)'"""
    t = batches["Data type"].value_counts()
    return f"n = {len(batches)} ({t.get('observed', 0)} observed + {t.get('synthetic', 0)} synthetic)"
