"""
DAY 3 BROWNIE: check the as-is map against all 38 batches and 4 operators
Run from the repo root:  python map_check.py
The map says: Filling and capping is the worst step (692 of 1388 min).
This script asks: is that true for EVERY batch and EVERY operator?
Writes outputs/map_check_batches.csv, outputs/map_check_operators.csv,
outputs/map_mismatches.txt
Downtime minutes are OBSERVED. Cause -> step mapping is ASSUMED (A8).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent
MAP_WORST = "Filling and capping"
MAP_TOTALS = {"Filling and capping": 692, "Syrup mixing": 385,
              "Labeling and coding": 220, "Packing": 91}   # numbers on the map
STEPS = list(MAP_TOTALS)

CAUSE_STEP = {  # same as generate_synthetic.py (A8)
    "Emergency stop": "Filling and capping", "Batch change": "Syrup mixing",
    "Labeling error": "Labeling and coding", "Inventory shortage": "Syrup mixing",
    "Product spill": "Filling and capping", "Machine adjustment": "Filling and capping",
    "Machine failure": "Filling and capping", "Batch coding error": "Labeling and coding",
    "Conveyor belt jam": "Packing", "Calibration error": "Filling and capping",
    "Label switch": "Labeling and coding", "Other": "Packing",
}

# ---------- 1. LOAD (raw is never edited) ----------
factors = pd.read_csv(ROOT / "raw" / "downtime_factors.csv")
downtime = pd.read_csv(ROOT / "raw" / "line_downtime.csv", skiprows=2, header=None,
                       names=["Batch"] + list(range(1, 13))).fillna(0)
batches = pd.read_csv(ROOT / "cleaned" / "batches_clean.csv")[["Batch", "Operator", "Product", "Day"]]

long = downtime.melt(id_vars="Batch", var_name="Factor", value_name="Minutes")
long = long.merge(factors, on="Factor")
long["Step"] = long["Description"].map(CAUSE_STEP)

# ---------- 2. MINUTES PER STEP FOR EACH BATCH ----------
per_batch = (long.pivot_table(index="Batch", columns="Step", values="Minutes",
                              aggfunc="sum", fill_value=0)
             .reindex(columns=STEPS, fill_value=0).reset_index())
per_batch = batches.merge(per_batch, on="Batch")
per_batch["Total downtime"] = per_batch[STEPS].sum(axis=1)
per_batch["Worst step"] = per_batch[STEPS].idxmax(axis=1)
per_batch["Tie"] = per_batch[STEPS].eq(per_batch[STEPS].max(axis=1), axis=0).sum(axis=1) > 1
per_batch.loc[per_batch["Total downtime"] == 0, ["Worst step", "Tie"]] = ["No downtime", False]
per_batch["Matches map"] = per_batch["Worst step"] == MAP_WORST
per_batch.to_csv(ROOT / "outputs" / "map_check_batches.csv", index=False)

# ---------- 3. MINUTES PER STEP FOR EACH OPERATOR ----------
per_op = per_batch.groupby("Operator")[STEPS].sum()
per_op["Batches"] = per_batch.groupby("Operator").size()
per_op["Worst step"] = per_op[STEPS].idxmax(axis=1)
per_op["Matches map"] = per_op["Worst step"] == MAP_WORST
per_op = per_op.reset_index()
per_op.to_csv(ROOT / "outputs" / "map_check_operators.csv", index=False)

# ---------- 4. CHECK THE MAP'S OWN NUMBERS ----------
lines = []
n = len(per_batch)
lines.append(f"MAP CHECK (n = {n} batches, 4 operators) - observed minutes, step mapping assumed (A8)\n")
lines.append("1. Step totals on the map vs data")
for step, on_map in MAP_TOTALS.items():
    real = per_batch[step].sum()
    lines.append(f"   {step:<22} map {on_map:>4}  data {real:>6.0f}  {'PASS' if real == on_map else 'MISMATCH'}")

mism = per_batch[~per_batch["Matches map"]]
lines.append(f"\n2. Batches whose worst step is NOT {MAP_WORST}: {len(mism)} of {n}")
for _, r in mism.iterrows():
    detail = ", ".join(f"{s} {r[s]:.0f}" for s in STEPS if r[s] > 0) or "0 min"
    lines.append(f"   {r['Batch']} ({r['Operator']}, {r['Product']}, {r['Day']}): worst = {r['Worst step']}{' (TIE)' if r['Tie'] else ''} [{detail}]")
lines.append("   Count by worst step: " + ", ".join(
    f"{k} {v}" for k, v in per_batch["Worst step"].value_counts().items()))

lines.append(f"\n3. Operators whose worst step is NOT {MAP_WORST}")
bad_ops = per_op[~per_op["Matches map"]]
if bad_ops.empty:
    lines.append("   none - all 4 operators match the map")
for _, r in per_op.iterrows():
    detail = ", ".join(f"{s} {r[s]:.0f}" for s in STEPS)
    tag = "OK" if r["Matches map"] else "MISMATCH"
    lines.append(f"   {r['Operator']:<7} (n = {r['Batches']}) worst = {r['Worst step']:<20} {tag}  [{detail}]")

text = "\n".join(lines)
(ROOT / "outputs" / "map_mismatches.txt").write_text(text, encoding="utf-8")
print(text)