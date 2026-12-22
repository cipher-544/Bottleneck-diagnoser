"""dataset.py - turns ANY uploaded process table into the same shape the soda demo uses (Day 6).

Why: judges may bring their own data (mess queue, library issues, order delivery...).
Opsight needs one row per case, its total time, its ideal time (time with zero delays)
and the minutes lost to each delay cause. Column names differ in every file, so we GUESS
which column is which, the user confirms, and build() turns it into the demo shape:
    batches : one row per case (Batch, Data type, Day, Product, Operator, Shift, Min batch time, Cycle min, ...)
    causes  : one row per case, one column per delay cause, minutes lost
    factors : cause list (no Operator Error tags for uploaded data)
No Streamlit here, so Day 7 tests can check it.
"""
from io import BytesIO

import pandas as pd

NONE = "(none)"

# role: (what the user sees, words that hint at it)
ROLES = {
    "Batch": ("Case ID (one row = one case)", ["batch", "case", "order", "ticket", "job", "id"]),
    "Cycle min": ("Total time per case (min)", ["cycle", "total", "lead", "duration", "elapsed", "turnaround"]),
    "Min batch time": ("Ideal time, zero delays (min)", ["ideal", "min batch", "standard", "std", "target", "processing", "service"]),
    "Day": ("Date or day", ["date", "day", "start", "created", "timestamp"]),
    "Product": ("Type / product (optional)", ["product", "type", "category", "item", "service", "flavor", "size"]),
    "Operator": ("Person / operator (optional)", ["operator", "staff", "worker", "agent", "person", "employee", "server"]),
    "Shift": ("Shift / time slot (optional)", ["shift", "slot", "period", "session"]),
}
NUMBER_ROLES = ("Cycle min", "Min batch time")


def read(raw, name):
    """File bytes -> table. CSV or Excel (first sheet)."""
    if name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(BytesIO(raw))
    return pd.read_csv(BytesIO(raw))


def _is_num(s):
    return pd.to_numeric(s, errors="coerce").notna().mean() > 0.9


def guess(df):
    """Best guess for each role + the delay-cause columns. The user fixes anything wrong."""
    used, roles = set(), {}
    for role, (_, words) in ROLES.items():
        best, best_score = None, 0
        for col in df.columns:
            if col in used:
                continue
            name = str(col).lower()
            score = sum(len(w) for w in words if w in name)          # longer word match = surer
            if role in NUMBER_ROLES and not _is_num(df[col]):
                score = 0
            if role in ("Product", "Operator", "Shift") and (_is_num(df[col]) or df[col].nunique() > 30):
                score = 0                                             # a group has a few repeating names
            if score > best_score:
                best, best_score = col, score
        if best is not None:
            roles[role] = best
            used.add(best)
    causes = [c for c in df.columns if c not in used and _is_num(df[c])]
    return {"roles": roles, "causes": causes}


def build(df, roles, cause_cols):
    """User's table + confirmed matching -> (batches, causes, factors, warnings).
    Raises ValueError with a plain message when the matching can't work."""
    roles = {k: v for k, v in roles.items() if v and v != NONE}
    if not cause_cols:
        raise ValueError("Pick at least one delay-cause column.")
    if "Cycle min" not in roles and "Min batch time" not in roles:
        raise ValueError("Pick the total time or the ideal time column (one of the two is enough).")
    warn = []
    d = df.reset_index(drop=True)

    cz = d[cause_cols].apply(pd.to_numeric, errors="coerce")
    if (cz < 0).any().any():
        warn.append(f"{int((cz < 0).sum().sum())} negative cause values were set to 0.")
    cz = cz.fillna(0).clip(lower=0)
    down = cz.sum(axis=1)

    num = lambda r: pd.to_numeric(d[roles[r]], errors="coerce") if r in roles else None
    cyc, ideal = num("Cycle min"), num("Min batch time")
    if cyc is None:                       # total = ideal + delays
        cyc = ideal + down
    if ideal is None:                     # ideal = total - delays
        ideal = (cyc - down).clip(lower=0)
    keep = cyc.notna() & ideal.notna() & (cyc > 0)
    if (~keep).sum():
        warn.append(f"{int((~keep).sum())} of {len(d)} rows had no usable time and were left out.")
    over = int((down[keep] > cyc[keep] + 0.01).sum())
    if over:
        warn.append(f"In {over} of {int(keep.sum())} rows the cause minutes add up to more than the total time. Check the columns.")
    d, cz, down, cyc, ideal = d[keep], cz[keep], down[keep], cyc[keep], ideal[keep]
    if d.empty:
        raise ValueError("No row has a usable time. Check the time columns.")

    ids = d[roles["Batch"]].astype(str) if "Batch" in roles else pd.Series([f"Case {i + 1}" for i in range(len(d))], index=d.index)
    if ids.duplicated().any():            # IDs must be unique, so repeats get a suffix
        ids = ids + ids.groupby(ids).cumcount().map(lambda k: "" if k == 0 else f"-{k + 1}")

    if "Day" in roles:
        when = pd.to_datetime(d[roles["Day"]], errors="coerce")
        day = when.dt.date.astype(str) if when.notna().mean() > 0.9 else d[roles["Day"]].astype(str)
    else:
        day = pd.Series("All", index=d.index)
    group = lambda r: d[roles[r]].fillna("Unknown").astype(str) if r in roles else pd.Series("All", index=d.index)

    batches = pd.DataFrame({
        "Batch": ids.values, "Data type": "observed", "Day": day.values,
        "Product": group("Product").values, "Operator": group("Operator").values, "Shift": group("Shift").values,
        "Min batch time": ideal.values, "Cycle min": cyc.values, "Processing min": ideal.values,
        "Waiting min": (cyc - ideal).clip(lower=0).values, "Downtime min": down.values,
        "Operator error min": 0.0, "Had delay": (down > 0).values, "Had rework": False,
    })
    causes = cz.set_axis(ids.values)
    causes = causes.loc[:, causes.sum() > 0]
    if causes.empty:
        raise ValueError("Every cause column is zero, so there is nothing to diagnose.")
    factors = pd.DataFrame({"Description": list(causes.columns), "Operator Error": "No"})
    return batches, causes, factors, warn
