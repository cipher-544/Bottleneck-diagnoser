"""stress_test.py - 20 kinds of data files with a known bottleneck. Checks whether Opsight finds it.
Run:  python stress_test.py   (prints PASS / WRONG / CRASH per kind)
"""
import sys, warnings, io, traceback
sys.path.insert(0, "."); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, dataset
from engine import summary
R = np.random.default_rng(7)

def pipeline(df, name="x.csv"):
    """Same path the app takes, accepting every default guess (what a judge who just clicks Next gets)."""
    buf = io.BytesIO(); df.to_csv(buf, index=False); raw = buf.getvalue()
    t = dataset.read(raw, name)
    t, notes, mode = dataset.prepare(t)
    if mode == "none": return {"mode": "none", "top": "-"}
    if mode == "steps":
        g = dataset.guess_steps(t)
        t, unit = dataset.reshape_steps(t, g["Case"], g["Step"], g["Start"], g["End"])
    g = dataset.guess(t)
    b, c, f, w = dataset.build(t, g["roles"], g["causes"])
    s = summary(b, c.set_axis(b["Batch"].values), {})
    share = c.sum().max() / c.sum().sum()
    return {"mode": mode, "top": s["Top step"], "share": round(100*share), "n": len(b), "roles": g["roles"], "causes": g["causes"], "warn": w}

def steps(n_cases, plan, start="2026-12-01 09:00", clock=True, shuffle=False):
    """plan: list of (step, work_min_fn, wait_min_fn). Returns step-level rows."""
    rows = []
    for i in range(n_cases):
        t = pd.Timestamp(start) + pd.Timedelta(minutes=int(R.integers(0, 600)))
        for k, (st, work, wait) in enumerate(plan, 1):
            t += pd.Timedelta(minutes=float(wait()))
            e = t + pd.Timedelta(minutes=float(work()))
            fmt = "%Y-%m-%d %H:%M" if clock else "%Y-%m-%d"
            rows.append({"case_id": f"C{i+1:03d}", "step": st, "start": t.strftime(fmt), "end": e.strftime(fmt)})
            t = e
    d = pd.DataFrame(rows)
    return d.sample(frac=1, random_state=1) if shuffle else d

U = lambda a, b: (lambda: R.uniform(a, b))
base = [("1. Receive", U(2,4), U(0,1)), ("2. Check", U(5,8), U(5,10)), ("3. Approve", U(3,5), U(60,90)), ("4. Ship", U(4,6), U(5,10))]
cases = {}

# 1 baseline case-level with causes
n=60; d = pd.DataFrame({"order_id":[f"O{i}" for i in range(n)], "date": pd.date_range("2026-12-01", periods=n, freq="6h").strftime("%Y-%m-%d"),
    "ideal_min": 30, "Machine stop": R.uniform(20,40,n).round(1), "Late material": R.uniform(2,8,n).round(1), "Staff absent": R.uniform(0,5,n).round(1)})
d["total_min"] = d.ideal_min + d[["Machine stop","Late material","Staff absent"]].sum(1)
cases["01 case rows + cause columns (normal)"] = (d, "Machine stop")
cases["02 step rows, clock times"] = (steps(50, base), "Wait before 3. Approve")
cases["03 step rows, dates only (exam-like)"] = (steps(50, [(s, U(0,1), (lambda w=w: w()*24*60/60)) for s,_,w in base], clock=False), "Wait before 3. Approve")
cases["04 step rows shuffled order"] = (steps(50, base, shuffle=True), "Wait before 3. Approve")
slow_work = [("1. Receive", U(2,4), U(0,1)), ("2. Check", U(5,8), U(2,4)), ("3. Approve", U(80,120), U(2,4)), ("4. Ship", U(4,6), U(2,4))]
cases["05 bottleneck is slow WORK, no queue"] = (steps(50, slow_work), "3. Approve (work time)")
cases["06 only 5 cases"] = (steps(5, base), "Wait before 3. Approve")
d = steps(50, base); one = d.case_id=="C001"; idx = d[one & (d.step=="4. Ship")].index
d.loc[idx, "start"] = "2026-12-20 09:00"; d.loc[idx, "end"] = "2026-12-20 09:05"
cases["07 one outlier case (data-entry typo)"] = (d, "Wait before 3. Approve")
d = steps(50, base); d["step"] = d["step"].replace({"3. Approve": "3. approve "}).where(R.random(len(d))<.5, d["step"])
cases["08 step names spelled two ways"] = (d, "Wait before 3. Approve")
d = steps(50, base); rw = d[(d.step=="2. Check") & d.case_id.isin([f"C{i:03d}" for i in range(1,11)])].copy()
rw["start"] = (pd.to_datetime(rw.start)+pd.Timedelta(minutes=300)).dt.strftime("%Y-%m-%d %H:%M"); rw["end"]=(pd.to_datetime(rw.start)+pd.Timedelta(minutes=6)).dt.strftime("%Y-%m-%d %H:%M")
cases["09 rework: a step repeats in 10 cases"] = (pd.concat([d, rw]), "Wait before 3. Approve")
d = steps(50, base); d["start"] = pd.to_datetime(d.start).dt.strftime("%m/%d/%Y %H:%M"); d["end"] = pd.to_datetime(d.end).dt.strftime("%m/%d/%Y %H:%M")
cases["10 US dates mm/dd (all days <= 12)"] = (d, "Wait before 3. Approve")
d = steps(50, base); d["start"] = pd.to_datetime(d.start).dt.strftime("%H:%M"); d["end"] = pd.to_datetime(d.end).dt.strftime("%H:%M")
cases["11 time only, no date (crosses midnight)"] = (d, "Wait before 3. Approve")
d = steps(50, base); d = d.drop(columns="end")
cases["12 no end column (start only)"] = (d, "Wait before 3. Approve (wait+work mixed)")
d = steps(50, base); d["case_id"] = d.case_id.str[1:].astype(int)
cases["13 numeric case IDs (1, 2, 3)"] = (d, "Wait before 3. Approve")
n=60; d = pd.DataFrame({"id":range(1,n+1), "total_min": 0.0, "Machine stop": R.uniform(20,40,n).round(1), "Late material": R.uniform(2,8,n).round(1),
    "batch_size_units": R.integers(200,500,n), "cost_rs": R.integers(1000,5000,n)})
d["total_min"] = 30 + d["Machine stop"] + d["Late material"]
cases["14 extra number columns (size, cost)"] = (d, "Machine stop")
n=60; d = pd.DataFrame({"order":[f"O{i}" for i in range(n)], "Machine stop (h)": R.uniform(1,2,n).round(2), "Late material (min)": R.uniform(20,40,n).round(1)})
d["total_min"] = 30 + d["Machine stop (h)"]*60 + d["Late material (min)"]
cases["15 cause columns in mixed units (h and min)"] = (d, "Machine stop (h)")
n=50; rows=[]
for i in range(n):
    t=pd.Timestamp("2026-12-01 09:00")+pd.Timedelta(minutes=int(R.integers(0,600))); r={"case":f"C{i}"}
    for s,wk,wt in base:
        t+=pd.Timedelta(minutes=wt()); r[f"{s} start"]=t.strftime("%Y-%m-%d %H:%M"); t+=pd.Timedelta(minutes=wk()); r[f"{s} end"]=t.strftime("%Y-%m-%d %H:%M")
    rows.append(r)
cases["16 wide format (start/end column per step)"] = (pd.DataFrame(rows), "Wait before 3. Approve")
n=60; d = pd.DataFrame({"ticket":[f"T{i}" for i in range(n)], "opened": pd.date_range("2026-12-01", periods=n, freq="3h")})
d["closed"] = d.opened + pd.to_timedelta(R.uniform(30,300,n), unit="min")
d["opened"]=d.opened.dt.strftime("%Y-%m-%d %H:%M"); d["closed"]=d.closed.dt.strftime("%Y-%m-%d %H:%M")
cases["17 case rows, start+end only, no causes"] = (d, "(cannot know: no causes)")
d = steps(50, base); d.loc[R.random(len(d))<.15, "end"] = None
cases["18 15% of end times missing"] = (d, "Wait before 3. Approve")
d = steps(50, base); d.loc[R.random(len(d))<.2, ["start","end"]] = None
cases["19 20% of step rows blank dates"] = (d, "Wait before 3. Approve")
n=60; d=pd.DataFrame({"Batch":[f"B{i}" for i in range(n)], "Machine stop": R.uniform(20,40,n).round(1), "Late material": R.uniform(2,8,n).round(1)})
d["Cycle"] = 30 + d["Machine stop"] + d["Late material"]; d.loc[R.random(n)<.3,"Machine stop"]=-5
cases["20 negative / bad cause values"] = (d, "Machine stop")

out=[]
for name,(df,truth) in cases.items():
    try:
        r = pipeline(df); top=r["top"]
        ok = (str(truth).split(" (")[0].strip().lower() in str(top).strip().lower()) if not truth.startswith("(") else None
        out.append((name, truth, top, r.get("share"), r.get("n"), "PASS" if ok else ("n/a" if ok is None else "WRONG"), "; ".join(r.get("warn", []))[:160]))
    except Exception as e:
        out.append((name, truth, "CRASH", None, None, "CRASH", f"{type(e).__name__}: {e}"[:160]))
res=pd.DataFrame(out, columns=["case","truth","app says","top %","n","verdict","notes"])
pd.set_option("display.width",250); pd.set_option("display.max_colwidth",80)
print(res.to_string(index=False)); res.to_csv("samples/tests/stress_results.csv", index=False)