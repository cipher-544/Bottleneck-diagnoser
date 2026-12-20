"""app.py - Day 6 dashboard (look comes from ui.py)
Run:  streamlit run app.py
Sample: n = 236 (38 observed + 198 synthetic) from combined.py. All maths in engine.py.
"""
import plotly.express as px
import streamlit as st
from combined import load, split_label
from engine import FIXES, CASES, apply_fixes, summary, idle_cost
import ui

st.set_page_config(page_title=ui.APP_NAME, page_icon=ui.ICON, layout="wide")
ui.inject()


@st.cache_data
def get_data():
    return load()


batches, causes, factors = get_data()
causes = causes.set_axis(batches["Batch"].values)
op_err = set(factors.loc[factors["Operator Error"] == "Yes", "Description"])

# ---------- SIDEBAR ----------
ui.sidebar_brand()
pick = {}
for col in ["Data type", "Product", "Operator", "Shift"]:
    opts = sorted(batches[col].unique())
    pick[col] = st.sidebar.multiselect(col, opts, default=opts)
days = sorted(batches["Day"].unique())
d_from, d_to = st.sidebar.select_slider("Days", options=days, value=(days[0], days[-1]))

mask = batches["Day"].between(d_from, d_to)
for col, chosen in pick.items():
    mask &= batches[col].isin(chosen)
b = batches[mask]
c = causes.loc[b["Batch"].values]

if b.empty:                                   # never break on empty filters
    ui.header("No data", "Nothing matches.", "", "Add some filters back in the sidebar.")
    st.stop()

s = summary(b, c)
clock = b["Cycle min"].sum()
ui.header(f"Soda line · {split_label(b)}", "Where does the time go?", "One clear bottleneck.",
          f"{s['Downtime min']} of {clock:.0f} minutes lost to stops. Find them, rank the fixes, test one.")

# ---------- KPI colours (docs/kpi_plan.md, A15) ----------
def level(x, green, red):
    return "green" if x <= green else ("red" if x >= red else "amber")

daily = b.groupby("Day").agg(wait=("Waiting min", "sum"), cyc=("Cycle min", "median"),
                             over=("Cycle min", lambda x: (x > 133).sum()), rew=("Had rework", "sum"))
names = {"green": "Green", "amber": "Amber", "red": "Red"}
backlog, rew_day = daily["wait"].median(), daily["rew"].median()
red_days = int((daily["over"] >= 2).sum())

tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Causes", "Operator × cause", "What-if"])

with tab1:
    ui.kpi_row([
        dict(label="Backlog · waiting min/day", value=backlog, unit="median day",
             color=level(backlog, 270, 468), note=names[level(backlog, 270, 468)]),
        dict(label="Median cycle", value=s["Median cycle"], unit="min",
             color=level(s["Median cycle"], 95, 119), note=names[level(s["Median cycle"], 95, 119)]),
        dict(label="Overdue · over 133 min", value=int((b["Cycle min"] > 133).sum()), unit=f"of {len(b)}",
             color="red" if red_days else "green", note=f"Red on {red_days} of {len(daily)} days"),
        dict(label="Rework batches/day", value=rew_day, unit="median day",
             color=level(rew_day, 4, 8), note=names[level(rew_day, 4, 8)]),
    ])
    top = c.sum().sort_values(ascending=False)
    top = top[top > 0]
    share = 100 * top.iloc[:3].sum() / top.sum()
    p1 = summary(b, apply_fixes(c, {"Operator training": 0.20, "Inventory reorder": 0.46}))
    ui.row(ui.dial(100 * (1 - s["Downtime min"] / clock), "Line efficiency", f"n = {len(b)}"),
           ui.bars("Top causes · minutes lost", f"Top 3 = {share:.1f}%", list(top.items())[:8]),
           ui.big_result("Extra batches · Phase 1 (likely)", p1["Extra batches"], 1, "Training + inventory reorder",
                         f"P90 {s['P90 cycle']} → {p1['P90 cycle']} min · {p1['Top step']} still the bottleneck"),
           cols="270px minmax(0,1.4fr) 300px")

with tab2:
    df = top.rename("Minutes").to_frame()
    df["Cum %"] = (100 * df["Minutes"].cumsum() / df["Minutes"].sum()).round(1)
    df["Operator error"] = ["Yes" if x in op_err else "No" for x in df.index]
    with st.container(border=True):
        st.plotly_chart(ui.dark(px.bar(df, y="Minutes", color="Operator error",
                                       title=f"Pareto of causes ({split_label(b)})")), width="stretch")
    with st.container(border=True):
        cause = st.selectbox("Drill down: pick a cause", list(df.index))
        hit = b[c[cause].to_numpy() > 0].assign(**{f"{cause} min": c.loc[c[cause] > 0, cause].values})
        st.write(f"{len(hit)} of {len(b)} batches had {cause}.")
        st.dataframe(hit[["Batch", "Data type", "Day", "Product", "Operator", "Shift", f"{cause} min", "Cycle min"]],
                     width="stretch", hide_index=True)

with tab3:
    with st.container(border=True):
        per = st.radio("Show", ["Total minutes", "Minutes per batch"], horizontal=True)
        g = c.groupby(b["Operator"].values)
        heat = g.sum() if per == "Total minutes" else g.mean().round(1)
        heat = heat.loc[:, heat.sum() > 0]
        fig = px.imshow(heat, text_auto=True, aspect="auto", title="Operator × cause (linked to, not caused by: A5)",
                        color_continuous_scale=["#0b1024", "#1d36c9", "#5b7cff", "#cfd8ff"])
        st.plotly_chart(ui.dark(fig, 460), width="stretch")
        st.caption("Batches per operator: " + ", ".join(f"{o} {n}" for o, n in b["Operator"].value_counts().items()))

with tab4:
    left, right = st.columns([1, 1], gap="medium")
    with left:
        with st.container(border=True):
            preset = st.radio("Start sliders at (A14 v2)", CASES, index=1, horizontal=True)
            i = CASES.index(preset)
            cuts = {}
            for fix, (cols, three) in FIXES.items():
                on = st.toggle(fix, value=fix in ("Operator training", "Inventory reorder"), key=f"on_{fix}")
                pct = st.slider(f"cut % · {', '.join(cols)}", 0, 90, int(round(three[i] * 100)),
                                key=f"{fix}_{preset}", disabled=not on)
                if on:
                    cuts[fix] = pct / 100
    after = summary(b, apply_fixes(c, cuts))
    with right:
        ui._h(ui.big_result("Extra batches", after["Extra batches"], 1, f"{len(cuts)} fix(es) on",
                            f"Bottleneck after: {after['Top step']} ({after['Top step min']} min)", d=0))
        ui.kpi_row([
            dict(label="Downtime", value=after["Downtime min"], unit="min", color="blue",
                 note=f"{after['Downtime min'] - s['Downtime min']} min"),
            dict(label="P90 cycle", value=after["P90 cycle"], dec=1, unit="min", color="blue",
                 note=f"{after['P90 cycle'] - s['P90 cycle']:+.1f} min"),
        ])
        with st.container(border=True):
            st.markdown("**₹ cost of downtime** · idle wages, Assumed (A17)")
            w1, w2 = st.columns(2)
            wage = w1.slider("Operator wage ₹/month", 18500, 30000, 22500, 500)
            crew = w2.slider("Workers on the line", 1, 15, 1)
            now, then = idle_cost(s["Downtime min"], wage, crew), idle_cost(after["Downtime min"], wage, crew)
            ui.kpi_row([dict(label="Idle wages now", value=now, pre="₹", unit="", color="red", note="before fixes"),
                        dict(label="After fixes", value=then, pre="₹", unit="", color="green",
                             note=f"saves ₹{now - then:,.0f}")])

ui.foot(f"{split_label(b)} · Hypothesis until a 2-week pilot · cut % sourced (A14 v2) · step mapping assumed (A8) · "
        "wages only, real loss needs profit per batch")