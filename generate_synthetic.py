"""
generate_synthetic.py
Makes a SYNTHETIC (made-up) event log for 2024-09-04 to 2024-09-28 that copies the patterns of the
real Maven soda-line data. Every row is labelled Data type = synthetic.

Why: the real data (38 batches, observed) has no arrival time, no step times
and no cost. The mentor asked for those, so we generate them, matched to the
real data, and keep the real data as our main evidence.

How it copies the real data:
- Product mix, operators, and day sizes are drawn from the real batches.
- Each synthetic batch copies the downtime minutes of a random REAL batch of
  the same product (bootstrap = resample with replacement). So cause shares
  and minutes per stop follow the real data.
- Minimum batch time per product comes from raw/products.csv (60 or 98 min).
- Steps, arrival plan and cost rate are OUR ASSUMPTIONS (see CONFIG and
  docs/assumptions.md A7-A10).

Run from repo root:  python generate_synthetic.py
Output: synthetic/event_log.csv, synthetic/batches_synthetic.csv,
        outputs/synthetic_check.txt
"""
from pathlib import Path
import numpy as np
import pandas as pd

# ---------------- CONFIG (assumptions, change here only) ----------------
SEED = 7                      # same seed = same data every run
FIRST_DAY = "2024-09-04"      # day after the real data ends (2024-09-03)
LAST_DAY = "2024-09-28"       # real + synthetic = one month (Aug 29 to Sep 28)
SKIP_SUNDAY = True            # real line had no batches on Sunday 2024-09-01
DAY_START = "06:00"
# Steps of a soda line and their share of the minimum batch time (assumed)
STEPS = [("Syrup mixing", 0.25), ("Filling and capping", 0.40),
         ("Labeling and coding", 0.20), ("Packing", 0.15)]
# Which step each downtime cause happens in (assumed)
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
PLANNED_GAP = {"600 ml": 75, "2 L": 110}  # minutes between planned order releases
COST_PER_MIN = 100            # Rs per lost line-minute (ESTIMATED)
# ------------------------------------------------------------------------

rng = np.random.default_rng(SEED)
root = Path(__file__).parent
(root / "synthetic").mkdir(exist_ok=True)
(root / "outputs").mkdir(exist_ok=True)

real = pd.read_csv(root / "cleaned/batches_clean.csv")
products = pd.read_csv(root / "raw/products.csv")
factors = pd.read_csv(root / "raw/downtime_factors.csv")
down = pd.read_csv(root / "raw/line_downtime.csv", skiprows=2, header=None,
                   names=["Batch"] + list(range(1, 13))).fillna(0)
down = down[pd.to_numeric(down["Batch"], errors="coerce").notna()]
down["Batch"] = down["Batch"].astype(int)
cause_name = dict(zip(factors["Factor"], factors["Description"]))
is_op_error = dict(zip(factors["Description"], factors["Operator Error"] == "Yes"))
real = real.merge(down, on="Batch")

day_sizes = real.groupby("Day").size()
day_sizes = day_sizes[day_sizes >= 5].tolist()      # skip the 1-batch day
prod_list = real["Product"].tolist()
operators = sorted(real["Operator"].unique())

events, batches = [], []
batch_id = 900001
days = [d for d in pd.date_range(FIRST_DAY, LAST_DAY)
        if not (SKIP_SUNDAY and d.day_of_week == 6)]
last_end = pd.Timestamp(FIRST_DAY)
for day in days:
    # a long day can run past midnight; the next day starts after it ends
    clock = max(pd.Timestamp(f"{day.date()} {DAY_START}"), last_end)
    n = int(rng.choice(day_sizes))
    # real days run 1-2 products in long runs; copy that
    run = list(rng.choice(prod_list, size=2))
    switch_at = int(rng.integers(n // 2, n + 1))
    ops = list(rng.permutation(operators))
    planned = pd.Timestamp(f"{day.date()} {DAY_START}")
    for i in range(n):
        prod = run[0] if i < switch_at else run[1]
        op = ops[(i // 4) % len(ops)]               # handover every 4 batches
        p = products[products["Product"] == prod].iloc[0]
        min_t = int(p["Min batch time"])
        # copy downtime from a random real batch of the same product
        donor = real[real["Product"] == prod].sample(1, random_state=rng.integers(1e9)).iloc[0]
        dt = {cause_name[f]: float(donor[f]) for f in range(1, 13) if donor[f] > 0}
        arrival = planned
        planned = planned + pd.Timedelta(minutes=PLANNED_GAP[p["Size"]])
        start = max(clock, arrival)
        t = start
        for step, share in STEPS:
            stop = sum(m for c, m in dt.items() if CAUSE_STEP[c] == step)
            causes = ", ".join(c for c in dt if CAUSE_STEP[c] == step) or "none"
            s_start, s_end = t, t + pd.Timedelta(minutes=share * min_t + stop)
            events.append({"Batch": batch_id, "Product": prod, "Category": p["Size"],
                           "Operator": op, "Step": step, "Arrival Time": arrival,
                           "Step Start Time": s_start, "Step End Time": s_end,
                           "Step downtime min": stop, "Downtime cause": causes})
            t = s_end
        downtime = sum(dt.values())
        op_err = sum(m for c, m in dt.items() if is_op_error[c])
        status = "Rework" if op_err > 0 else ("Delayed" if downtime > 0 else "On time")
        queue_wait = (start - arrival).total_seconds() / 60
        batches.append({"Batch": batch_id, "Day": str(day.date()), "Product": prod,
                        "Category": p["Size"], "Operator": op, "Arrival Time": arrival,
                        "Start": start, "Completion Time": t, "Min batch time": min_t,
                        "Cycle min": (t - start).total_seconds() / 60,
                        "Queue wait min": queue_wait, "Downtime min": downtime,
                        "Operator error min": op_err, "Status": status,
                        "Cost Rs (estimated)": downtime * COST_PER_MIN,
                        "Copied from real batch": int(donor["Batch"]),
                        "Data type": "synthetic"})
        for e in events[-len(STEPS):]:
            e["Completion Time"], e["Status"], e["Data type"] = t, status, "synthetic"
        clock = t
        last_end = t
        batch_id += 1

ev = pd.DataFrame(events)
bt = pd.DataFrame(batches)
ev.to_csv(root / "synthetic/event_log.csv", index=False)
bt.to_csv(root / "synthetic/batches_synthetic.csv", index=False)

# ---------------- checks: does synthetic look like real? ----------------
def cause_share(table):
    s = table.sum()
    return (s[s > 0] / s.sum() * 100).round(1)

real_c = cause_share(real[list(range(1, 13))].rename(columns=cause_name))
syn_rows = []
for b in batches:
    donor = real[real["Batch"] == b["Copied from real batch"]].iloc[0]
    syn_rows.append({cause_name[f]: donor[f] for f in range(1, 13)})
syn_c = cause_share(pd.DataFrame(syn_rows))
comp = pd.DataFrame({"Real % (n=38)": real_c, f"Synthetic % (n={len(bt)})": syn_c}).fillna(0)
comp = comp.sort_values("Real % (n=38)", ascending=False)

wasted = (bt["Cycle min"] - bt["Min batch time"]).sum()
lines = [
    "SYNTHETIC DATA CHECK (all synthetic rows are labelled 'synthetic')",
    f"Batches: real n = {len(real)}, synthetic n = {len(bt)} over {len(days)} working days ({FIRST_DAY} to {LAST_DAY})",
    f"Median cycle min: real {real['Cycle min'].median():.0f}, synthetic {bt['Cycle min'].median():.0f}",
    f"Batches with delay: real {(real['Downtime min'] > 0).sum()} of {len(real)}, "
    f"synthetic {(bt['Downtime min'] > 0).sum()} of {len(bt)}",
    f"Wasted = downtime check: {wasted:.0f} = {bt['Downtime min'].sum():.0f} "
    f"-> {'PASS' if abs(wasted - bt['Downtime min'].sum()) < 0.01 else 'FAIL'}",
    f"Every step ends after it starts: "
    f"{'PASS' if (ev['Step End Time'] >= ev['Step Start Time']).all() else 'FAIL'}",
    f"Each batch starts after its order arrives and after the last batch ends: "
    f"{'PASS' if ((bt['Start'] >= bt['Arrival Time']).all() and (bt['Start'].iloc[1:].values >= bt['Completion Time'].iloc[:-1].values).all()) else 'FAIL'}",
    f"Queue wait min: median {bt['Queue wait min'].median():.0f}, max {bt['Queue wait min'].max():.0f}",
    f"Estimated cost of downtime: Rs {bt['Cost Rs (estimated)'].sum():,.0f} at Rs {COST_PER_MIN}/min",
    "",
    "Downtime share by cause:",
    comp.to_string(),
]
(root / "outputs/synthetic_check.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
