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
import re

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


def is_excel(name):
    return str(name).lower().endswith((".xlsx", ".xls"))


def sheet_names(raw, name):
    """Sheet names of an Excel file ([] for CSV)."""
    return list(pd.ExcelFile(BytesIO(raw)).sheet_names) if is_excel(name) else []


def _read_csv(raw):
    """CSV in any common encoding, with , ; tab or | between values. Title lines above the table are fine."""
    import csv
    from io import StringIO
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if "\x00" in text or not text.strip():
        raise ValueError("This file has no readable table in it")
    lines = [l for l in text.splitlines() if l.strip()][:200]

    def width(sep):                       # the column count most lines agree on
        counts = pd.Series([len(r) for r in csv.reader(lines, delimiter=sep)])
        return int(counts.mode().iloc[0]), float((counts == counts.mode().iloc[0]).mean())
    sep = max([",", ";", "\t", "|"], key=lambda s: (width(s)[0] > 1, width(s)[1] > 0.6, width(s)[0]))
    n = max(len(r) for r in csv.reader(lines, delimiter=sep))
    return pd.read_csv(StringIO(text), sep=sep, header=None, names=range(n), dtype=str, engine="python",
                       skip_blank_lines=True, quotechar='"')


def _tidy(t):
    """Raw grid -> table: drop empty rows/columns, find the header row (title lines above it are skipped),
    give every column a unique name, and turn number-looking text into numbers."""
    t = t.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
    if t.empty:
        raise ValueError("The file is empty.")
    top = t.head(15)
    filled = top.notna().sum(axis=1)
    texty = top.apply(lambda r: pd.to_numeric(r.dropna().astype(str).str.replace(",", ""), errors="coerce").isna().mean(), axis=1)
    ok = (filled >= max(2, filled.max() * 0.5)) & (texty >= 0.6)  # header = first wide row that is mostly words
    h = int(ok.idxmax()) if ok.any() else 0                      # title lines above it are skipped
    names, seen = [], {}
    for i, v in enumerate(t.iloc[h]):
        n = str(v).strip() if pd.notna(v) and str(v).strip() else f"Column {i + 1}"
        seen[n] = seen.get(n, 0) + 1
        names.append(n if seen[n] == 1 else f"{n} ({seen[n]})")
    t = t.iloc[h + 1:].set_axis(names, axis=1).dropna(how="all").reset_index(drop=True)
    for c in t.columns:
        s = t[c].dropna()
        txt = s.astype(str).str.replace(",", "").str.strip()
        if s.empty or txt.str.fullmatch(r"0\d+").any():          # "007" is an ID, keep it as text
            continue
        num = pd.to_numeric(txt, errors="coerce")
        if num.notna().all():                                     # every filled cell is a number -> number column
            t[c] = pd.to_numeric(t[c].astype(str).str.replace(",", "").str.strip(), errors="coerce")
    return t


def read(raw, name, sheet=None):
    """File bytes -> table. CSV, or one Excel sheet. No sheet given = the biggest sheet
    (a README or notes sheet is usually first, the data sheet is usually the biggest)."""
    if not is_excel(name):
        return _tidy(_read_csv(raw))
    if sheet:
        return _tidy(pd.read_excel(BytesIO(raw), sheet_name=sheet, header=None))
    tables = pd.read_excel(BytesIO(raw), sheet_name=None, header=None)
    return _tidy(max(tables.values(), key=lambda t: t.dropna(how="all").size))


# ---------- times written as text: "1:20:00", "01:20", "1h 20m", "45 min", "2 days" -> minutes ----------
_UNITS = {"d": 1440, "day": 1440, "days": 1440, "h": 60, "hr": 60, "hrs": 60, "hour": 60, "hours": 60,
          "m": 1, "min": 1, "mins": 1, "minute": 1, "minutes": 1, "s": 1 / 60, "sec": 1 / 60, "secs": 1 / 60,
          "second": 1 / 60, "seconds": 1 / 60}


def _one_duration(v):
    import re
    s = str(v).strip().lower()
    if not s or s in ("nan", "none", "nat"):
        return None
    if re.fullmatch(r"\d+:\d{1,2}(:\d{1,2})?", s):              # 1:20 (h:mm) or 1:20:30 (h:mm:ss)
        p = [float(x) for x in s.split(":")]
        return p[0] * 60 + p[1] + (p[2] / 60 if len(p) == 3 else 0)
    parts = re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]+)", s)
    if parts and re.fullmatch(r"(\s*\d+(?:\.\d+)?\s*[a-z]+\s*,?)+", s) and all(u in _UNITS for _, u in parts):
        return sum(float(n) * _UNITS[u] for n, u in parts)
    return None


def to_minutes(s):
    """A text column of durations -> minutes (None where it can't be read)."""
    return pd.to_numeric(s.map(_one_duration), errors="coerce")


def day_first(s):
    """03/04/2026: 3 April (India, UK) or March 4 (US)? Look at the file: a first part above 12 means day first,
    a second part above 12 means month first. If every date could be both, day first (Indian files)."""
    import re
    parts = s.dropna().astype(str).str.extract(r"^\s*(\d{1,2})[/.-](\d{1,2})[/.-]\d{2,4}")
    parts = parts.dropna().astype(int)
    if parts.empty:
        return None                                  # 2026-12-03 style or real dates: nothing to decide
    if (parts[0] > 12).any():
        return True
    if (parts[1] > 12).any():
        return False
    return True


def to_dt(s):
    """Text or dates -> datetimes, reading 03/04 the way this file writes dates."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s
    df_ = day_first(s)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if df_ is None:
            return pd.to_datetime(s, errors="coerce", format="mixed")
        return pd.to_datetime(s, errors="coerce", dayfirst=df_, format="mixed")


def _is_num(s):
    s = s.dropna()
    return len(s) > 0 and pd.to_numeric(s, errors="coerce").notna().mean() > 0.9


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
    not_time = ["cost", "price", "rs", "₹", "inr", "amount", "qty", "quantity", "units", "size", "count", "weight",
                "kg", "litre", "score", "marks", "rating", "age", "id", "no.", "number", "roll", "phone", "year"]
    word = lambda c, w: re.search(rf"(^|[^a-z]){re.escape(w)}([^a-z]|$)", str(c).lower())
    causes = [c for c in df.columns if c not in used and _is_num(df[c])
              and (str(c).startswith(("Wait before ", "Work in ")) or not any(word(c, w) for w in not_time))]   # our own step columns always count
    if "Cycle min" in roles:              # a "cause" bigger than the whole case time is not minutes lost
        tot = pd.to_numeric(df[roles["Cycle min"]], errors="coerce")
        causes = [c for c in causes if (pd.to_numeric(df[c], errors="coerce") <= tot * 1.01).mean() > 0.9]
    return {"roles": roles, "causes": causes}


def build(df, roles, cause_cols):
    """User's table + confirmed matching -> (batches, causes, factors, warnings).
    Raises ValueError with a plain message when the matching can't work."""
    roles = {k: v for k, v in roles.items() if v and v != NONE}
    cause_cols = [c for c in (cause_cols or []) if c in df.columns and c not in roles.values()]
    if "Cycle min" not in roles and "Min batch time" not in roles:
        raise ValueError("Pick the total time or the ideal time column (one of the two is enough).")
    if not cause_cols and "Cycle min" not in roles:
        raise ValueError("With no delay-cause columns, Opsight needs the total time column.")
    warn = []
    d = df.reset_index(drop=True)

    num = lambda r: pd.to_numeric(d[roles[r]], errors="coerce") if r in roles else None
    cyc, ideal = num("Cycle min"), num("Min batch time")
    if cause_cols:
        cz = d[cause_cols].apply(pd.to_numeric, errors="coerce")
        if (cz < 0).any().any():
            warn.append(f"{int((cz < 0).sum().sum())} negative cause values were set to 0.")
        cz = cz.fillna(0).clip(lower=0)
    else:                                  # no causes in the file: the only "cause" is time above the ideal
        if ideal is None:
            ideal = cyc.clip(upper=cyc.quantile(0.10))           # a case faster than P10 has no delay
            warn.append(f"No ideal time or causes in the file. Assumed ideal = the fastest 10% of cases "
                        f"(P10 = {cyc.quantile(0.10):.1f}); everything above it counts as delay. Assumption, not a fact.")
        cz = pd.DataFrame({"Delay beyond ideal": (cyc - ideal).clip(lower=0).fillna(0)})
        warn.append("No delay-cause columns, so Opsight shows how much delay there is, not why. Add cause columns to find the bottleneck.")
    down = cz.sum(axis=1)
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
    q1, q3 = cyc.quantile(.25), cyc.quantile(.75)
    far = cyc > q3 + 3 * (q3 - q1) if q3 > q1 else cyc > 10 * cyc.median()
    if far.any() and len(cyc) >= 10:
        big = cz[far].sum().sum() / max(cz.sum().sum(), 1e-9)
        warn.append(f"{int(far.sum())} of {len(cyc)} cases are far slower than the rest and hold {100 * big:.0f}% of all delay. "
                    "Check them for typos before trusting the bottleneck (filter them out to compare).")
    if d.empty:
        raise ValueError("No row has a usable time. Check the time columns.")

    ids = d[roles["Batch"]].astype(str) if "Batch" in roles else pd.Series([f"Case {i + 1}" for i in range(len(d))], index=d.index)
    if ids.duplicated().any():            # IDs must be unique, so repeats get a suffix
        ids = ids + ids.groupby(ids).cumcount().map(lambda k: "" if k == 0 else f"-{k + 1}")

    if "Day" in roles:
        when = to_dt(d[roles["Day"]])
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


# ============ one row per STEP -> one row per CASE (Day 8) ============
# Some files log every step of a case on its own row (case S001 step 1, S001 step 2, ...) with dates only.
# Opsight needs one row per case, so we reshape: total time = last end - first start,
# and "Wait before <step>" = time between the previous step ending and this step starting.
# The AI may only POINT at the four columns; this code does all the maths, so the same file always gives the same answer.
STEP_ROLES = {
    "Case": ("Case ID (repeats on every step)", ["case", "batch", "order", "ticket", "job", "id"]),
    "Step": ("Step name", ["step", "stage", "activity", "task", "event"]),
    "Start": ("Step start (date or time)", ["start", "begin", "from", "in", "date"]),
    "End": ("Step end (optional)", ["end", "finish", "done", "out", "close", "to"]),
}


def _is_date(s):
    if _is_num(s):
        return False
    try:
        f = s.dropna()
        return len(f) >= max(2, 0.5 * len(s)) and to_dt(f).notna().mean() > 0.9   # judge only the filled cells
    except Exception:
        return False


def guess_steps(df):
    """If the table looks like one row per step, guess the 4 columns. Else None (= already one row per case)."""
    if len(df) < 4:
        return None
    dates = [c for c in df.columns if _is_date(df[c])]
    text = [c for c in df.columns if c not in dates and not _is_num(df[c])]
    if not dates or not text:
        return None

    def best(cands, words):
        score = lambda c: sum(len(w) for w in words if w in str(c).lower())
        top = max(cands, key=score, default=None)
        return top if top is not None and score(top) > 0 else None

    ints = [c for c in df.columns if c not in dates and _is_num(df[c])
            and (pd.to_numeric(df[c], errors="coerce").dropna() % 1 == 0).all()]   # 1, 2, 3 can be case IDs too
    repeats = [c for c in text + ints if 2 <= df[c].nunique() <= len(df) / 2]   # an ID that comes back on several rows
    case = best(repeats, STEP_ROLES["Case"][1])
    if case is None:
        return None
    steps = [c for c in text if c != case and df[c].nunique() >= 2 and not df.duplicated([case, c]).mean() > 0.5]
    step = best(steps, STEP_ROLES["Step"][1])
    if step is None:
        return None
    start = best(dates, ["start", "begin", "from"]) or dates[0]
    end = best([c for c in dates if c != start], STEP_ROLES["End"][1][:5]) or next((c for c in dates if c != start), None)
    return {"Case": case, "Step": step, "Start": start, "End": end}


def reshape_steps(df, case, step, start, end=None):
    """One row per step -> (one row per case, unit). unit is 'min' when the file has clock times, else 'days'."""
    d = df.copy()
    d[step] = d[step].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    first = d.groupby(d[step].str.casefold())[step].agg(lambda x: x.mode().iloc[0])   # "3. approve " = "3. Approve"
    d[step] = d[step].str.casefold().map(first)
    d["_s"] = to_dt(d[start])
    d["_e"] = to_dt(d[end]) if end else d["_s"]
    if _time_only(d[start]):                                   # "23:50" then "00:10": the clock passed midnight
        d = _roll_midnight(d, case)
    d = d[d["_s"].notna() & d[case].notna()].copy()
    if d.empty:
        raise ValueError("No step has a usable start date.")
    d["_e"] = d["_e"].fillna(d["_s"]).where(d["_e"].fillna(d["_s"]) >= d["_s"], d["_s"])
    stamps = pd.concat([d["_s"], d["_e"]])
    unit, sec = ("min", 60) if (stamps != stamps.dt.normalize()).any() else ("days", 86400)
    d["_n"] = pd.to_numeric(d[step].astype(str).str.extract(r"^\s*(\d+)")[0], errors="coerce")   # "3. Verify" -> 3
    d = d.sort_values([case, "_s", "_n", "_e"], na_position="last")
    prev_end = d.groupby(case)["_e"].cummax().groupby(d[case]).shift()           # latest end so far (steps may overlap)
    d["_wait"] = ((d["_s"] - prev_end).dt.total_seconds() / sec).clip(lower=0).fillna(0)
    d["_pos"] = d.groupby(case).cumcount()

    g = d.groupby(case, sort=False)
    out = pd.DataFrame({case: list(g.groups)})
    out["Start date"] = g["_s"].min().dt.date.astype(str).values
    out[f"Total cycle time ({unit})"] = ((g["_e"].max() - g["_s"].min()).dt.total_seconds() / sec).round(2).values
    for c in df.columns:                              # text that is the same on every step of a case (section, product...)
        if c not in (case, step, start, end) and d[c].notna().any() and not str(c).startswith("Unnamed") \
                and not _is_num(df[c]) and not _is_date(df[c]) \
                and d.groupby(case)[c].nunique(dropna=False).max() == 1:
            out[c] = g[c].first().values
    order = d.groupby(step)["_pos"].mean().sort_values().index                    # steps in their usual order
    wait = d.pivot_table(index=case, columns=step, values="_wait", aggfunc="sum").reindex(out[case]).fillna(0)
    for s in order[1:]:                                                            # nothing waits before the first step
        out[f"Wait before {s} ({unit})"] = wait[s].round(2).values
    if end:                                                                        # a slow step can be slow WORK, not a queue
        d["_work"] = ((d["_e"] - d["_s"]).dt.total_seconds() / sec).clip(lower=0)
        work = d.pivot_table(index=case, columns=step, values="_work", aggfunc="sum").reindex(out[case]).fillna(0)
        for s in order:
            if work[s].sum() > 0:
                out[f"Work in {s} ({unit})"] = work[s].round(2).values
    return out, unit


def _time_only(s):
    return s.dropna().astype(str).str.strip().str.fullmatch(r"\d{1,2}:\d{2}(:\d{2})?").mean() > 0.9


def _roll_midnight(d, case):
    """Clock times with no date: inside a case, a time earlier than the one before it means the next day."""
    d = d.sort_index()                                        # keep the order the file wrote the steps in
    out = []
    for _, g in d.groupby(case, sort=False):
        add, last, S, E = pd.Timedelta(0), None, [], []
        for s, e in zip(g["_s"], g["_e"]):
            for v, lst in ((s, S), (e, E)):
                if pd.notna(v):
                    if last is not None and v + add < last:
                        add += pd.Timedelta(days=1)
                    last = v + add
                lst.append(v + add if pd.notna(v) else v)
        g = g.copy(); g["_s"], g["_e"] = S, E; out.append(g)
    return pd.concat(out)


# ============ make any table ready (Day 9) ============
def prepare(df):
    """Any table -> (table, notes, mode). mode: "steps" (one row per step), "case" (ready to match),
    or "none" (no time anywhere, so only a data profile can be shown). Plain code, no AI."""
    d, notes = df.copy(), []
    wide = _wide_to_steps(d)
    if wide is not None:                                        # "Check start", "Check end" columns -> one row per step
        d = wide
        notes.append("One column pair per step (start/end) was turned into one row per step.")
    for c in list(d.columns):                                   # "Stop (h)" -> minutes, so every cause is in the same unit
        k = _unit_factor(c)
        if k and _is_num(d[c]):
            d[c] = pd.to_numeric(d[c], errors="coerce") * k
            new = re.sub(r"\s*[\(\[]\s*(h|hr|hrs|hours?|s|sec|secs|seconds?|d|days?)\s*[\)\]]\s*$", " (min)", str(c), flags=re.I)
            d = d.rename(columns={c: new})
            notes.append(f"'{c}' was in another unit; turned into minutes as '{new}'.")
    for c in d.columns:                                         # "1h 20m" style text -> minutes
        clock_name = re.search(r"start|begin|end|finish|from|to|in|out|at|arriv|left|open|clos", str(c).lower())
        if not _is_num(d[c]) and d[c].notna().any() and not (clock_name and _time_only(d[c])):   # "09:15" under 'start' is a clock time
            m = to_minutes(d[c])
            if m[d[c].notna()].notna().mean() > 0.9:
                d[c] = m
                notes.append(f"'{c}' was written as text times; turned into minutes.")
    if guess_steps(d):
        return d, notes, "steps"
    g = guess(d)
    if "Cycle min" not in g["roles"] and "Min batch time" not in g["roles"]:
        dates = [c for c in d.columns if _is_date(d[c])]
        if len(dates) >= 2:                                      # start and end stamps -> total time
            score = lambda c, w: sum(len(x) for x in w if x in str(c).lower())
            start = max(dates, key=lambda c: score(c, ["start", "begin", "open", "created", "in", "arriv"]))
            end = max([c for c in dates if c != start], key=lambda c: score(c, ["end", "finish", "close", "done", "out", "resolv"]))
            s, e = to_dt(d[start]), to_dt(d[end])
            if (e < s).mean() > 0.5:
                s, e, start, end = e, s, end, start
            stamps = pd.concat([s, e]).dropna()
            unit, sec = ("min", 60) if (stamps != stamps.dt.normalize()).any() else ("days", 86400)
            col = f"Total time ({unit})"
            d[col] = ((e - s).dt.total_seconds() / sec).where(e >= s)
            notes.append(f"Total time = '{end}' minus '{start}', in {unit}." +
                         (f" Wherever Opsight says min, read {unit}." if unit != "min" else ""))
    has_time = any(_is_num(d[c]) and pd.to_numeric(d[c], errors="coerce").gt(0).any() and d[c].nunique() < len(d) * 0.999
                   or str(c).startswith("Total time") for c in d.columns)
    return d, notes, ("case" if has_time else "none")


def _unit_factor(col):
    m = re.search(r"[\(\[]\s*(h|hr|hrs|hours?|s|sec|secs|seconds?|d|days?)\s*[\)\]]\s*$", str(col), flags=re.I)
    return _UNITS.get(m.group(1).lower()) if m else None


def _wide_to_steps(d):
    """Columns like '2. Check start' / '2. Check end' (one pair per step) -> long table, or None."""
    pairs = {}
    for c in d.columns:
        m = re.fullmatch(r"(.+?)[\s_-]*(start|begin|end|finish)", str(c).strip(), flags=re.I)
        if m:
            pairs.setdefault(m.group(1).strip(), {})["start" if m.group(2).lower() in ("start", "begin") else "end"] = c
    pairs = {k: v for k, v in pairs.items() if "start" in v}
    if len(pairs) < 2:
        return None
    used = {c for v in pairs.values() for c in v.values()}
    ids = [c for c in d.columns if c not in used]
    if not ids:
        return None
    rows = []
    for k, v in pairs.items():
        part = d[ids].copy()
        part["Step"], part["Step start"] = k, d[v["start"]]
        part["Step end"] = d[v["end"]] if "end" in v else None
        rows.append(part)
    return pd.concat(rows, ignore_index=True)


def profile(df):
    """What Opsight can say about any table: one line per column (Fact, counted)."""
    rows = []
    for c in df.columns:
        s = df[c]
        kind = "number" if _is_num(s) else "date" if _is_date(s) else "text"
        rows.append({"Column": str(c), "Type": kind, "Filled": int(s.notna().sum()), "Missing": int(s.isna().sum()),
                     "Different values": int(s.nunique()),
                     "Most common": str(s.mode().iloc[0])[:40] if s.notna().any() and kind != "number" else "",
                     "Median": round(float(pd.to_numeric(s, errors='coerce').median()), 2) if kind == "number" else None})
    return pd.DataFrame(rows)


def count_clues(df, top=3):
    """No times in the file: count how often each value appears in the text columns that look like
    steps, statuses or problems (2 to 30 different values). Counts are Facts; reading them as the
    bottleneck is only a Hypothesis."""
    out = {}
    for c in df.columns:
        s = df[c].dropna().astype(str)
        if _is_num(df[c]) or _is_date(df[c]) or not (2 <= s.nunique() <= 30) or len(s) < 5:
            continue
        out[str(c)] = s.value_counts()
    score = lambda c: sum(len(w) for w in ["step", "stage", "status", "problem", "issue", "cause", "reason", "queue", "stuck"]
                          if w in c.lower())
    return dict(sorted(out.items(), key=lambda kv: -score(kv[0]))[:top])