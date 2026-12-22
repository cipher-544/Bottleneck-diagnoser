"""
DAY 3: Fishbone (Ishikawa) diagram of line downtime
Run from the repo root:  python fishbone.py
Uses the COMBINED sample: 38 observed + 198 synthetic batches = 236 (27 working days).
Data comes from combined.py. Writes outputs/fishbone.png
Hypotheses (red italic H:) come from docs/five_whys.md.
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent

# ---------- 1. LOAD full sample: 38 observed + 198 synthetic ----------
from combined import load
batches, causes, factors = load()
batches = batches.set_index("Batch")
n = len(batches)
n_real = int((batches["Data type"] == "observed").sum())
n_syn = n - n_real
total = causes.to_numpy().sum()
clock = batches["Cycle min"].sum()
days = batches["Day"].nunique()

def m(cause):
    """'Machine adjustment 1809 min (68 hits)' from the combined table"""
    mins, hits = causes[cause].sum(), int((causes[cause] > 0).sum())
    return f"{cause} {mins:.0f} min ({hits} hit{'s' if hits != 1 else ''})"


opx = factors.set_index("Description")["Operator Error"]
op_err = sum(causes[c].sum() for c in causes.columns if opx[c] == "Yes")
co = batches.index[batches["Product"] == "CO-600"]
inv_co = causes.loc[co, "Inventory shortage"].sum()
inv_all = causes["Inventory shortage"].sum()
day_dt = batches.groupby("Day")["Downtime min"].sum()
worst_day = day_dt.idxmax()
real_days = batches[batches["Data type"] == "observed"].groupby("Day")["Downtime min"].sum()
worst_real = real_days.idxmax()

# 6M categories -> causes. O = observed minutes, H = hypothesis (5 Whys)
BONES = {
    "Machine": [m("Machine adjustment"), m("Machine failure"), m("Labeling error"),
                m("Calibration error"), m("Conveyor belt jam")],
    "Method": [m("Batch change"), m("Label switch"),
               "H: no preventive maintenance schedule", "H: no setup checklist per product"],
    "Material": [m("Inventory shortage"), "H: no reorder point / safety stock",
                 f"{inv_co:.0f} of {inv_all:.0f} min on CO-600"],
    "Man (people)": [m("Batch coding error"), m("Product spill"),
                     f"Operator-error tag: {op_err:.0f} of {total:.0f} min"],
    "Measurement": [f"'Other' {causes['Other'].sum():.0f} min has no clear cause", "No step-level timestamps in data",
                    "Batch 422148 date likely mislogged"],
    "Environment": [f"Worst real day: {pd.Timestamp(worst_real):%b %d}, {real_days.max():.0f} min",
                    f"Worst day overall: {pd.Timestamp(worst_day):%b %d}, {day_dt.max():.0f} min",
                    "Sundays off; Sep 1 no batches"],
}

fig, ax = plt.subplots(figsize=(18, 9))
ax.set_xlim(0, 18)
ax.set_ylim(-0.4, 9.2)
ax.axis("off")

spine_y, head_x = 4.5, 14.6
ax.annotate("", xy=(head_x, spine_y), xytext=(0.6, spine_y),
            arrowprops=dict(arrowstyle="-|>", lw=3, color="black"))
ax.text(head_x + 0.15, spine_y,
        f"PROBLEM\n{total:.0f} of {clock:.0f} line minutes\nlost to downtime ({total/clock:.0%})\nn = {n} batches\n({n_real} real + {n_syn} synthetic)",
        va="center", fontsize=12, weight="bold",
        bbox=dict(fc="#f8cecc", ec="#b85450", boxstyle="round,pad=0.5"))

xs = [3.0, 7.0, 11.0]
for i, (cat, causes) in enumerate(BONES.items()):
    top = i < 3
    x = xs[i % 3]
    y_end = 8.1 if top else 0.9
    ax.plot([x, x + 1.6], [y_end, spine_y], color="#444444", lw=2)
    ax.text(x, y_end + (0.3 if top else -0.3), cat, ha="center",
            va="bottom" if top else "top", fontsize=12, weight="bold",
            bbox=dict(fc="#dae8fc", ec="#6c8ebf", boxstyle="round,pad=0.3"))
    for j, c in enumerate(causes):
        frac = (j + 1) / (len(causes) + 1)
        yy = y_end + (spine_y - y_end) * frac
        xx = x + 1.6 * frac
        ax.plot([xx - 0.25, xx], [yy, yy], color="#888888", lw=1)
        hyp = c.startswith("H:")
        ax.text(xx - 0.3, yy, c, ha="right", va="center", fontsize=8.5,
                style="italic" if hyp else "normal",
                color="#b85450" if hyp else "black")

ax.text(0.6, 9.05, f"Fishbone: why the soda line loses time (Aug 29 to Sep 28 2024, {days} working days)",
        fontsize=15, weight="bold")
ax.text(0.6, -0.3, f"Minutes: {n_real} real + {n_syn} synthetic batches (synthetic copies real cause mix: adds precision, not new truth). Red italic 'H:' = hypothesis "
        "from 5 Whys, not proven.\nCauses are 'linked to' downtime, not proven to cause it.",
        fontsize=9, color="#555555")

out = ROOT / "outputs" / "fishbone.png"
plt.savefig(out, dpi=120, bbox_inches="tight")
print(f"Saved {out}  (total downtime {total:.0f} of {clock:.0f} min, n = {n}: {n_real} real + {n_syn} synthetic)")
