"""app.py - Opsight dashboard (the look comes from ui.py)
Run:  streamlit run app.py
Data comes from combined.py, all maths from engine.py (unchanged). This file only decides what to show.
"""
import pandas as pd
import plotly.express as px
import streamlit as st
from combined import load, split_label
from engine import FIXES, CASES, apply_fixes, summary, idle_cost, generic_fixes
from combined import CAUSE_STEP
import ai_helper
import dataset
from fishbone_chart import fishbone
import ui

st.set_page_config(page_title=ui.APP_NAME, page_icon=ui.ICON, layout="wide")
ui.inject()

ss = st.session_state
ss.setdefault("page", "home")            # "home" or "dash"
ss.setdefault("tab", "Overview")
ss.setdefault("src", "Demo (soda line)")   # chosen in the Data source popup
ss.setdefault("chat", [])                  # Ask AI history: (role, text)
if not ss.get("seen_intro"):             # the splash plays once per visit
    ss.seen_intro = True
    ui.intro()


def day_label(d):
    """2024-08-29 -> '29 Aug'; plain numbers -> 'Day 3'."""
    try:
        return pd.to_datetime(d).strftime("%d %b")
    except Exception:
        return f"Day {d}"


def go(page, tab=None):
    ss.page = page
    if tab:
        ss.tab = tab


# ============================ HOME ============================
if ss.page == "home":
    ui.hide_sidebar()
    ui.home_nav()
    left, right = st.columns([1.05, 1], gap="large", vertical_alignment="center")
    with left:
        ui.home_hero_text()
        b1, b2, _ = st.columns([1.15, .7, 1])
        b1.button("Open the dashboard  →", type="primary", on_click=go, args=("dash", "Overview"))
        b2.button("Test a fix", on_click=go, args=("dash", "What-if"))
        ui.home_hero_note()
    with right:
        ui.home_illustration()
    ui.home_sections()
    ui.foot("Gaps between teams are pointers, not proof. Results stay a hypothesis until a pilot confirms them.")
    st.stop()


# ============================ DASHBOARD ============================
@st.cache_data
def get_demo():
    return load()


@st.cache_data
def get_file(raw, name, sheet=None):
    return dataset.read(raw, name, sheet)


@st.cache_data
def get_sheets(raw, name):
    return dataset.sheet_names(raw, name)


@st.cache_data
def prepare(df):
    return dataset.prepare(df)


def no_time_screen(df):
    """File has no time at all. A bottleneck needs time, so show only counts (Fact) and say what they can't prove."""
    ui.header("Your data", "No time in this file.", f"{len(df)} rows, {len(df.columns)} columns.",
              "A bottleneck is the step where the most time is lost, so Opsight needs a time column to find it. "
              "Below are counts only: a clue (Hypothesis), not proof. Add a time, a duration, or start and end dates to find the real bottleneck.")
    clues = dataset.count_clues(df)
    for col, vc in clues.items():
        with st.container(border=True):
            st.markdown(f"**{col}** · how often each value appears · Fact, n = {int(vc.sum())}")
            fig = px.bar(x=vc.values[:12][::-1], y=vc.index[:12][::-1].astype(str), orientation="h", labels={"x": "Rows", "y": ""})
            fig.update_traces(marker_color="#6c7cff")
            fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            st.caption(f"Most common: {vc.index[0]} ({int(vc.iloc[0])} of {int(vc.sum())} rows). "
                       "Hypothesis: if this column is a step or status, the biggest bar may be where work piles up. Test: time those cases.")
    if not clues:
        st.info("No column has a few repeating values to count, so there is no clue to show.")
    with st.expander("Every column (Fact)"):
        st.dataframe(dataset.profile(df), hide_index=True, width="stretch")
    ui.foot("No time, no bottleneck. Counts are clues, not proof.")
    st.stop()


@st.cache_data
def reshape(df, case, step, start, end):
    return dataset.reshape_steps(df, case, step, start, end)


def step_screen(df, g, key):
    """File has one row per STEP. Opsight (or the AI) points at 4 columns, the user confirms, code reshapes it."""
    ui.header("Your data", "One row per step?", f"{len(df)} rows, {df[g['Case']].nunique()} cases.",
              "This file logs every step on its own row. Opsight needs one row per case, so it can reshape it: "
              "total time, and the wait before each step. Check the four columns, then press Reshape.")
    st.dataframe(df.head(5), hide_index=True, width="stretch")
    if st.button("Ask AI to pick these columns", icon=":material/auto_awesome:", key=f"sai_btn_{key}"):
        with st.spinner("Matching..."):
            m = ai_helper.match_columns(df, {r: lab for r, (lab, _) in dataset.STEP_ROLES.items()}, ai_helper.get_key())
        if m:
            ss[f"sai_{key}"] = m[0]
            ss[f"sai_v_{key}"] = ss.get(f"sai_v_{key}", 0) + 1
        else:
            st.info("No AI key or no answer, so the normal guess stays.")
    if ss.get(f"sai_{key}"):
        g = {**g, **ss[f"sai_{key}"]}
        st.caption("AI suggestion loaded (Hypothesis). The AI only picks columns; Opsight's code does the maths.")
    v = ss.get(f"sai_v_{key}", 0)
    cols = [dataset.NONE] + list(df.columns)
    picks, left, right = {}, *st.columns(2)
    for i, (role, (label, _)) in enumerate(dataset.STEP_ROLES.items()):
        pre = g.get(role)
        picks[role] = (left if i % 2 == 0 else right).selectbox(
            label, cols, index=cols.index(pre) if pre in cols else 0, key=f"s_{role}_{key}_{v}")
    a, b = st.columns(2)
    if a.button("Reshape  →", type="primary", key=f"rs_{key}", width="stretch"):
        p = {r: (c if c != dataset.NONE else None) for r, c in picks.items()}
        if not (p["Case"] and p["Step"] and p["Start"]):
            st.error("Pick the case, the step and the start column.")
            st.stop()
        try:
            reshape(df, p["Case"], p["Step"], p["Start"], p["End"])
        except Exception as e:
            st.error(f"Could not reshape: {e}")
            st.stop()
        ss.steps, ss.mapped = (key, p), None
        st.rerun()
    if b.button("No, it is already one row per case", key=f"rs_no_{key}", width="stretch"):
        ss.steps, ss.mapped = (key, None), None
        st.rerun()
    st.stop()


def match_columns(df, ds):
    """Column matching screen: Opsight guesses, the user confirms. Stops the page until 'Use this data'."""
    g = dataset.guess(df)
    ui.header("Your data", "Match your columns.", f"{len(df)} rows, {len(df.columns)} columns.",
              "I guessed each one. Fix anything wrong, then press Use this data.")
    st.dataframe(df.head(5), hide_index=True, width="stretch")
    if st.button("Ask AI to match columns", icon=":material/auto_awesome:", key=f"aim_btn_{ds}"):
        with st.spinner("Matching..."):
            m = ai_helper.match_columns(df, {r: lab for r, (lab, _) in dataset.ROLES.items()}, ai_helper.get_key())
        if m:
            num_ok = lambda col: pd.to_numeric(df[col], errors="coerce").notna().mean() > 0.9
            r_ok = {r: col for r, col in m[0].items() if r not in dataset.NUMBER_ROLES or num_ok(col)}
            ss[f"aim_{ds}"] = (r_ok, [col for col in m[1] if num_ok(col)])
            ss[f"aim_v_{ds}"] = ss.get(f"aim_v_{ds}", 0) + 1
        else:
            st.info("No AI key or no answer, so the normal guess stays.")
    if ss.get(f"aim_{ds}"):
        g = {"roles": ss[f"aim_{ds}"][0], "causes": ss[f"aim_{ds}"][1]}
        st.caption("AI suggestion loaded (Hypothesis). Check every box before you press Use this data.")
    v = ss.get(f"aim_v_{ds}", 0)
    cols = [dataset.NONE] + list(df.columns)
    roles, left, right = {}, *st.columns(2)
    for i, (role, (label, _)) in enumerate(dataset.ROLES.items()):
        pre = g["roles"].get(role)
        roles[role] = (left if i % 2 == 0 else right).selectbox(
            label, cols, index=cols.index(pre) if pre in cols else 0, key=f"r_{role}_{ds}_{v}")
    numeric = [c for c in df.columns if pd.to_numeric(df[c], errors="coerce").notna().mean() > 0.9]
    picked = set(roles.values())
    cause_cols = st.multiselect("Delay-cause columns (minutes lost to each cause; leave empty if your file has none)", numeric,
                                default=[c for c in g["causes"] if c in numeric and c not in picked], key=f"cc_{ds}_{v}")
    st.caption("Optional: group causes into process steps, so Opsight can name the bottleneck step. "
               "Leave a step the same as its cause to treat each cause as its own step.")
    steps = st.data_editor(pd.DataFrame({"Cause": cause_cols, "Process step": cause_cols}),
                           disabled=["Cause"], hide_index=True, width="stretch", key=f"steps_{ds}_{len(cause_cols)}")
    if st.button("Use this data  →", type="primary", key=f"use_{ds}"):
        try:
            dataset.build(df, roles, cause_cols)
        except ValueError as e:
            st.error(str(e))
            st.stop()
        ss.roles, ss.cause_cols = roles, cause_cols
        ss.cause_step = {r["Cause"]: (r["Process step"] or r["Cause"]) for r in steps.to_dict("records")}
        ss.mapped = ds
        st.rerun()
    st.stop()


# ---------- SIDEBAR: brand, menu, data source, filter card ----------
ui.sidebar_brand()
ui.sidebar_nav(ss.tab, go)


@st.dialog("Data source")
def data_dialog():
    """Popup: pick demo or your own file. The file is kept in session state, so it stays after the popup closes."""
    opts = ["Demo (soda line)", "My file"]
    choice = st.radio("Data", opts, index=opts.index(ss.src), horizontal=True, label_visibility="collapsed")
    f = None
    if choice == "My file":
        f = st.file_uploader("CSV or Excel (one row per case, or one row per step)", type=["csv", "xlsx", "xls"], key="upload")
        if ss.get("up_name"):
            st.caption(f"Loaded now: {ss.up_name}")
        raw, name = (f.getvalue(), f.name) if f is not None else (ss.get("up_bytes"), ss.get("up_name"))
        names = get_sheets(raw, name) if raw else []
        sheet = None
        if len(names) > 1:
            opts = ["Biggest sheet (auto)"] + names
            now = ss.get("up_sheet") if f is None else None
            sheet = st.selectbox("Excel sheet with the data", opts, index=opts.index(now) if now in opts else 0)
            sheet = None if sheet == opts[0] else sheet
    a, b2 = st.columns(2)
    if a.button("Use this data", type="primary", width="stretch"):
        if choice == "My file" and f is None and not ss.get("up_bytes"):
            st.warning("Pick a file first.")
            return
        if f is not None:
            ss.up_bytes, ss.up_name = f.getvalue(), f.name
        if choice == "My file" and (f is not None or sheet != ss.get("up_sheet")):
            ss.up_sheet, ss.mapped, ss.steps = sheet, None, None
        ss.src = choice
        st.rerun()
    if choice == "My file" and ss.get("mapped") and b2.button("Change column matching", width="stretch"):
        ss.mapped, ss.steps = None, None
        st.rerun()


st.sidebar.button(f"Data source · {'Demo' if ss.src.startswith('Demo') else ss.get('up_name', 'My file')}",
                  icon=":material/database:", key="data_btn", on_click=lambda: ss.update(open_data=True), width="stretch")
if ss.pop("open_data", False):
    data_dialog()


def new_problem():
    """AI page: the user types any slow process. AI drafts steps, causes, an as-is map and a data template (all Hypothesis)."""
    ui.header("New problem", "Any process.", "Drafted in seconds.",
              "Describe a slow process. Opsight drafts the steps, likely causes, an as-is map and a data template. Everything is a hypothesis.")
    with st.container(border=True):
        q = st.text_area("Describe the slow process", placeholder="Mess queue is slow at lunch", key="np_q", height=110)
        asked = st.button("Draft a plan", type="primary", key="np_go")
    if asked and not q.strip():
        st.warning("Type the problem first.")
    elif asked:
        with st.spinner("Drafting..."):
            ss.np_plan = ai_helper.draft_plan(q.strip(), ai_helper.get_key())
    if ss.get("np_plan"):
        plan, used_ai = ss.np_plan
        with st.container(border=True):
            st.markdown(f"**{plan['title']}** · Hypothesis")
            st.caption(f"Start: {plan['start']} · End: {plan['end']} · Unit of work: {plan['unit']}")
            st.graphviz_chart(ai_helper.plan_dot(plan), width="stretch")
            st.caption("As-is map (draft). Red notes = likely delay causes. "
                       + (f"Rework loop: {plan['rework']}" if plan["rework"] else ""))
        with st.container(border=True):
            st.markdown("**How to collect the data**")
            st.markdown("\n".join(f"- {t}" for t in plan["collect"]))
            st.download_button("Download data template (CSV)", ai_helper.plan_csv(plan), "opsight_template.csv", "text/csv",
                               icon=":material/download:")
            st.caption("Fill one row per case, then press Data source in the sidebar and upload it. The columns match automatically.")
        st.caption("AI draft · check every line before you rely on it" if used_ai else "Template (no AI key) · Hypothesis")
    ui.foot("AI drafts are hypotheses, never facts. Collect the data, then load it to find the real bottleneck.")
    st.stop()


if ss.tab == "New problem":
    new_problem()

warnings = []
UNIT = "min"                                  # time unit shown in the header; a step file can be in hours or days
if ss.src == "My file":
    if not ss.get("up_bytes"):
        ui.header("Your data", "Upload a file.", "", "Press Data source in the sidebar and drop a CSV or Excel file. One row = one case.")
        st.stop()
    try:
        raw_df = get_file(ss.up_bytes, ss.up_name, ss.get("up_sheet"))
    except Exception as e:
        ui.header("Your data", "Could not open this file.", "", f"{e}. Try saving it again as CSV or .xlsx, or pick another sheet in Data source.")
        st.stop()
    raw_df, notes, mode = prepare(raw_df)
    if mode == "none":
        no_time_screen(raw_df)
    note = " ".join(notes) or None
    key0 = f"{ss.up_name}-{ss.get('up_sheet')}-{len(raw_df)}-{len(raw_df.columns)}"
    sg = dataset.guess_steps(raw_df) if mode == "steps" else None
    if sg and (not ss.get("steps") or ss.steps[0] != key0):
        step_screen(raw_df, sg, key0)
    if sg and ss.steps[1]:
        p = ss.steps[1]
        n_rows = len(raw_df)
        raw_df, unit = reshape(raw_df, p["Case"], p["Step"], p["Start"], p["End"])
        UNIT = unit
        note = f"Reshaped {n_rows} step rows into {len(raw_df)} cases (one row each)." # type: ignore
        if unit != "min":
            note += f" Times are in {unit}: wherever Opsight says min, read {unit}."
        note = " ".join([*notes, note])
    ds = f"{key0}-{len(raw_df)}-{len(raw_df.columns)}"
    if ss.get("mapped") != ds:
        match_columns(raw_df, ds)
    try:
        batches, causes, factors, warnings = dataset.build(raw_df, ss.roles, ss.cause_cols)
    except Exception as e:
        ui.header("Your data", "This matching does not work.", "", f"{e}")
        if st.button("Change column matching", type="primary"):
            ss.mapped = None
            st.rerun()
        st.stop()
    if note:
        warnings = [note] + warnings
    STEP_MAP = {**{c: c for c in causes.columns}, **ss.get("cause_step", {})}
    FIX_LIST, DEMO = generic_fixes(causes.columns), False
else:
    batches, causes, factors = get_demo()
    ds, STEP_MAP, FIX_LIST, DEMO = "demo", CAUSE_STEP, FIXES, True


def summ(bb, cc):
    return summary(bb, cc, STEP_MAP)


def fix(cc, cuts):
    return apply_fixes(cc, cuts, FIX_LIST)


causes = causes.set_axis(batches["Batch"].values)
op_err = set(factors.loc[factors["Operator Error"] == "Yes", "Description"])

FILTERS = ["Data type", "Product", "Operator", "Shift"]
OPTS = {col: sorted(batches[col].unique()) for col in FILTERS}
days = sorted(batches["Day"].unique())


def reset():
    for col, opts in OPTS.items():
        ss[f"f_{col}_{ds}"] = list(opts)
    ss[f"f_days_{ds}"] = (days[0], days[-1])


pick = {}
with st.sidebar.expander("Filters", expanded=False):
    for col in FILTERS:                                   # every list is chips now, like the mock
        if len(OPTS[col]) < 2:                            # one value only (e.g. uploads with no Shift): no chips
            pick[col] = OPTS[col]
            continue
        if hasattr(st, "pills"):
            pick[col] = st.pills(col, OPTS[col], selection_mode="multi", default=OPTS[col], key=f"f_{col}_{ds}") or []
        else:                                             # older Streamlit: normal multiselect
            pick[col] = st.multiselect(col, OPTS[col], default=OPTS[col], key=f"f_{col}_{ds}")
    if len(days) > 1:
        d_from, d_to = st.select_slider("Days", options=days, value=(days[0], days[-1]), key=f"f_days_{ds}")
    else:
        d_from = d_to = days[0]
    st.button("Reset filters", on_click=reset, key="reset_btn")

mask = batches["Day"].between(d_from, d_to)
for col, chosen in pick.items():
    mask &= batches[col].isin(chosen)
b = batches[mask]
st.sidebar.markdown(f'<div style="border-top:1px solid rgba(255,255,255,.07);padding-top:12px;color:#6f78a0;font-size:12px;'
                    f'display:flex;justify-content:space-between"><span>In view</span><span><b style="color:#fff;font-weight:400">'
                    f'{len(b)}</b> of {len(batches)}</span></div>', unsafe_allow_html=True)

for w in warnings:                            # data problems found while reading the upload
    st.warning(w)
if b.empty:                                   # never break on empty filters
    ui.header("No data", "Nothing matches.", "", "Add some filters back in the sidebar.")
    st.stop()
c = causes.loc[b["Batch"].values]

s = summ(b, c)
clock = b["Cycle min"].sum()
top = c.sum().sort_values(ascending=False)
top = top[top > 0]
share = 100 * top.iloc[:3].sum() / top.sum() if len(top) else 0

ui.header(f"{ss.tab} · {len(b)} cases", f"{s['Top step']} is the bottleneck.", f"{s['Downtime min']:,.0f} {UNIT} lost to stops.",
          f"Fix this step first. The top three causes explain {share:.0f}% of the loss.")

# ---------- facts: the ONLY numbers the AI may use (all from engine/summary above) ----------
FACTS = {
    "Data": split_label(b), "Cases in view": len(b), "Clock minutes": round(float(clock)),
    "Downtime minutes": round(float(s["Downtime min"])), "Line efficiency %": round(100 * (1 - s["Downtime min"] / clock), 1),
    "Median cycle min": s["Median cycle"], "P90 cycle min": s["P90 cycle"],
    "Bottleneck step": s["Top step"], "Bottleneck step minutes": s["Top step min"],
    "Top cause": top.index[0] if len(top) else "-", "Top 3 causes share %": round(share, 1),
    "Cause minutes (cases hit)": {k: f"{v:.0f} min ({int((c[k] > 0).sum())} of {len(b)} cases)" for k, v in top.items()},
    "Downtime minutes by operator": {k: round(float(v)) for k, v in c.groupby(b["Operator"].values).sum().sum(axis=1).items()},
    "Cases by operator": {k: int(v) for k, v in b["Operator"].value_counts().items()},
}
_, rep_c, info = st.columns([13, 1, 1])
if ss.tab == "Overview":                    # executive summary lives on Overview only
    rep_c.button("", icon=":material/description:", key="sum_btn", help="Executive summary (AI)", on_click=lambda: ss.update(open_sum=True))
info.button("", icon=":material/info:", key="info_btn", help="Explain this page (AI)", on_click=lambda: ss.update(open_info=True))


# ---------- KPI colours (docs/kpi_plan.md, A15) ----------
def level(x, green, red):
    return "green" if x <= green else ("red" if x >= red else "amber")


def per_day(bb):
    return bb.groupby("Day").agg(wait=("Waiting min", "sum"), cyc=("Cycle min", "median"),
                                 over=("Cycle min", lambda x: (x > LIMIT).sum()), rew=("Had rework", "sum"))


if DEMO:
    LIMIT, T_WAIT, T_CYC, T_REW = 133, (270, 468), (95, 119), (4, 8)
else:                                         # no plant targets for uploads: lower/upper third of the full data (Assumed)
    LIMIT = round(float(batches["Cycle min"].quantile(.9)))
    full = per_day(batches)
    third = lambda x: (round(float(x.quantile(1 / 3)), 1), round(float(x.quantile(2 / 3)), 1))
    T_WAIT, T_CYC, T_REW = third(full["wait"]), third(batches["Cycle min"]), third(full["rew"])
daily = b.groupby("Day").agg(wait=("Waiting min", "sum"), cyc=("Cycle min", "median"),
                             over=("Cycle min", lambda x: (x > LIMIT).sum()), rew=("Had rework", "sum"))
names = {"green": "Green", "amber": "Amber", "red": "Red"}
backlog, rew_day = daily["wait"].median(), daily["rew"].median()
red_days = int((daily["over"] >= 2).sum())

# the sidebar menu picks the section (replaces the old tab bar)
TAB = ss.tab if ss.tab in ("Overview", "Causes", "Operator × cause", "What-if", "Ask AI") else "Overview"

# ============================ OVERVIEW ============================
if TAB == "Overview":
    ui.kpi_row([
        dict(label="Backlog · waiting min/day", value=backlog, unit="median day", spark=list(daily["wait"]),
             color=level(backlog, *T_WAIT), note=names[level(backlog, *T_WAIT)]),
        dict(label="Median cycle", value=s["Median cycle"], unit="min", spark=list(daily["cyc"]),
             color=level(s["Median cycle"], *T_CYC), note=names[level(s["Median cycle"], *T_CYC)]),
        dict(label=f"Overdue · over {LIMIT} min", value=int((b["Cycle min"] > LIMIT).sum()), unit=f"of {len(b)}", spark=list(daily["over"]),
             color="red" if red_days else "green", note=f"Red on {red_days} of {len(daily)} days"),
        dict(label="Rework batches/day", value=rew_day, unit="median day", spark=list(daily["rew"]),
             color=level(rew_day, *T_REW), note=names[level(rew_day, *T_REW)]),
    ])
    P1 = {"Operator training": 0.20, "Inventory reorder": 0.46} if DEMO else {f"Cut {k}": 0.20 for k in top.index[:2]}
    p1 = summ(b, fix(c, P1))
    g = b.groupby("Day")["Cycle min"]
    ui.row(ui.gauge(100 * (1 - s["Downtime min"] / clock), "Line efficiency", f"n = {len(b)}"),
           ui.ribbon([day_label(d) for d in daily.index], list(g.quantile(.25)), list(g.median()), list(g.quantile(.90)), LIMIT),
           ui.big_result("Extra batches · Phase 1 (likely)", p1["Extra batches"], 1, "Training + inventory reorder" if DEMO else "Top 2 causes cut 20% (Assumed)",
                         f"Downtime {s['Downtime min']:,.0f} → {p1['Downtime min']:,.0f} min<br>P90 {s['P90 cycle']} → {p1['P90 cycle']} min<br>{p1['Top step']} still the bottleneck"),
           cols="290px minmax(0,1fr) 270px")
    ui.row(ui.calendar([day_label(d) for d in daily.index], list(daily["wait"]), *T_WAIT),
           ui.bars("Top causes · minutes lost", f"Top 3 = {share:.1f}%", list(top.items())[:8]),
           cols="minmax(0,1.25fr) minmax(0,1fr)")

def send_fix(name):
    """Turn a fix on in the Fix simulator and open it. The user still sets the cut %."""
    ss.extra_on = list(set(ss.get("extra_on", [])) | {name})
    ss.fixv = ss.get("fixv", 0) + 1                   # new toggle keys, so the new default shows
    ss.tab = "What-if"


# ============================ CAUSES ============================
if TAB == "Causes":
    ui._h(ui.pareto([(n, float(v), n in op_err) for n, v in list(top.items())[:8]]))
    with st.container(border=True):
        st.markdown("**Fishbone · causes grouped by process step**")
        st.caption("Each cause shows minutes lost and how many cases it hit. Red = the bottleneck step. "
                   + ("Step mapping assumed (A8)." if DEMO else "Steps come from your cause → step matching."))
        st.plotly_chart(fishbone(c, STEP_MAP, len(b)), width="stretch", config={"displayModeBar": False})
    with st.container(border=True):
        st.markdown("**AI fix ideas · top 3 causes** · Hypothesis")
        if st.button("Draft 5 Whys + fixes", icon=":material/auto_awesome:", key=f"fix_btn_{ds}"):
            with st.spinner("Thinking..."):
                ss.fix_ideas = ai_helper.fix_ideas(list(top.index[:3]), FACTS, ai_helper.get_key())
        if ss.get("fix_ideas"):
            ideas, used_ai, bad = ss.fix_ideas
            for x in ideas:
                with st.expander(x["cause"]):
                    st.markdown("**5 Whys**\n" + "\n".join(f"{i + 1}. {w}" for i, w in enumerate(x["whys"])))
                    st.markdown("**Fix ideas**\n" + "\n".join(f"- {f}" for f in x["fixes"]))
                    sims = [n for n, (cols, _) in FIX_LIST.items() if x["cause"] in cols]
                    if sims:
                        st.button(f"Test in Fix simulator: {sims[0]}", key=f"send_{x['cause']}_{ds}",
                                  on_click=send_fix, args=(sims[0],))
            if bad:
                st.warning(f"{', '.join(f'{y:g}' for y in bad)} not found in Opsight's numbers. Treat as unverified.")
            st.caption(("AI draft" if used_ai else "Template (no AI key)") + " · you set the cut % in the Fix simulator, never the AI")
    with st.container(border=True):
        cause = st.selectbox("Drill down: pick a cause", list(top.index))
        hit = b[c[cause].to_numpy() > 0].assign(**{f"{cause} min": c.loc[c[cause] > 0, cause].values})
        st.write(f"{len(hit)} of {len(b)} batches had {cause}.")
        st.dataframe(hit[["Batch", "Data type", "Day", "Product", "Operator", "Shift", f"{cause} min", "Cycle min"]]
                     .sort_values(f"{cause} min", ascending=False), width="stretch", hide_index=True)

# ============================ OPERATOR × CAUSE ============================
if TAB == "Operator × cause":
    grp = b["Operator"].values
    tot_op = c.groupby(grp).sum()                      # minutes per operator per cause
    n_op = b["Operator"].value_counts()
    per_op = tot_op.div(n_op.reindex(tot_op.index), axis=0)          # minutes per batch
    team = c.mean()                                                  # team minutes per batch, per cause
    keep = [x for x in top.index if x in per_op.columns][:7]
    vs = (per_op[keep] / team[keep].replace(0, float("nan")) - 1) * 100   # % above / below the team
    lost = per_op.sum(axis=1)
    team_lost = c.sum(axis=1).mean()
    ui.op_cards([dict(name=o, batches=int(n_op[o]), per=float(lost[o]), vs=(lost[o] / team_lost - 1) * 100 if team_lost else 0)
                 for o in tot_op.index])
    ok = vs.loc[[o for o in vs.index if n_op[o] >= 10]]              # ignore operators with very few batches
    if ok.notna().any().any():
        o, k = ok.stack().idxmax()
        if ok.loc[o, k] > 0:
            ui.callout(f"<b style='font-weight:500'>Standout:</b> {ui.esc(o)} on {ui.esc(k)}, {ok.loc[o, k]:+.0f}% vs team. "
                       "A pointer worth checking, not proof of cause (A5).")
    mode = st.radio("Show", ["Total minutes", "Per batch", "Vs team"], index=2, horizontal=True, label_visibility="collapsed")
    if mode == "Total minutes":
        m, div, scale, fmt = tot_op[keep], False, float(tot_op[keep].to_numpy().max()), (lambda v: f"{v:.0f}")
    elif mode == "Per batch":
        m, div, scale, fmt = per_op[keep].round(1), False, float(per_op[keep].to_numpy().max()), (lambda v: f"{v:.1f}")
    else:
        m, div, scale, fmt = vs, True, 100.0, (lambda v: f"{v:+.0f}%")
    cells = [[None if v != v else float(v) for v in m.loc[o]] for o in m.index]
    ui._h(f'<div class="glass" style="margin-top:6px"><div class="lbl">Operator × cause</div>'
          f'<div style="font-size:13px;color:#8a93bd;margin:4px 0 14px">'
          f'{"Red means more lost time than the team, green means less" if div else "Darker blue means more minutes"}. '
          f'Linked to, not caused by (A5).</div>{ui.heat(list(m.index), keep, cells, div, fmt, scale)}</div>')

# ============================ WHAT-IF ============================
if TAB == "What-if":
    left, right = st.columns([1, 1], gap="medium")
    with left:
        with st.container(border=True):
            preset = st.radio("Start sliders at (A14 v2)", CASES, index=1, horizontal=True)
            i = CASES.index(preset)
            cuts = {}
            ON = (("Operator training", "Inventory reorder") if DEMO else tuple(f"Cut {k}" for k in top.index[:2])) + tuple(ss.get("extra_on", []))
            for name, (cols, three) in FIX_LIST.items():
                on = st.toggle(name, value=name in ON, key=f"on_{name}_{ds}_{ss.get('fixv', 0)}")
                pct = st.slider(f"cut % · {', '.join(cols)}", 0, 90, int(round(three[i] * 100)),
                                key=f"{name}_{preset}_{ds}", disabled=not on)
                if on:
                    cuts[name] = pct / 100
    after = summ(b, fix(c, cuts))
    with right:
        ui._h(ui.big_result("Extra batches", after["Extra batches"], 1, f"{len(cuts)} fix(es) on",
                            f"Bottleneck after: {after['Top step']} ({after['Top step min']} min)", d=0))
        ui.kpi_row([
            dict(label="Downtime", value=after["Downtime min"], unit="min", color="blue",
                 note=f"{after['Downtime min'] - s['Downtime min']:+,.0f} min"),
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
        with st.expander("Pilot check: predicted vs actual"):
            pf = st.file_uploader("Pilot data (same columns as your main data)", type=["csv", "xlsx", "xls"], key="pilot")
            if pf:
                try:
                    pdf = dataset.read(pf.getvalue(), pf.name)
                    g = dataset.guess(pdf)
                    saved = ss.get("roles") and ss.get("cause_cols")          # the matching you confirmed for your own file
                    ok_cols = saved and all(v in pdf.columns for v in [*ss.roles.values(), *ss.cause_cols] if v != dataset.NONE)
                    roles, cause_cols = (ss.roles, ss.cause_cols) if ok_cols else (g["roles"], g["causes"])
                    pb, pc, _, pwarn = dataset.build(pdf, roles, cause_cols)
                    pc = pc.set_axis(pb["Batch"].values)
                    real = summ(pb, pc)
                    k = "Mean cycle" if "Mean cycle" in after else "Median cycle"   # same number on both sides
                    st.write(f"Predicted {k.lower()} {after[k]:.1f} min, actual {real[k]:.1f} min (n = {len(pb)})")
                    for w in pwarn:
                        st.caption(w)
                    if len(pb) < 20:
                        st.caption("Small pilot: treat this as a weak signal.")
                    if real[k] <= after[k] * 1.05:
                        st.success("Fact: the fix worked")
                    else:
                        st.error("Hypothesis dropped: the fix did not deliver")
                    st.caption("Predicted uses the filters and fixes currently on screen.")
                    pf_facts = {"Predicted cycle min": round(float(after[k]), 1), "Actual cycle min": round(float(real[k]), 1),
                                "Pilot cases": len(pb), "Cases before": len(b),
                                "Verdict": "Fact: the fix worked" if real[k] <= after[k] * 1.05 else "Hypothesis dropped: the fix did not deliver",
                                "Fixes on (cut %)": {n: f"{x * 100:.0f}%" for n, x in cuts.items()} or {"none": "0%"},
                                "Cause minutes per case before": {n: round(float(x), 1) for n, x in c.mean().items() if x > 0},
                                "Cause minutes per case in pilot": {n: round(float(x), 1) for n, x in pc.mean().items() if x > 0}}
                    if st.button("Explain this verdict (AI)", icon=":material/auto_awesome:", key="pilot_ai"):
                        with st.spinner("Reading the pilot..."):
                            t, used_ai, bad = ai_helper.explain_pilot(pf_facts, ai_helper.get_key())
                        st.markdown(t)
                        if bad:
                            st.warning(f"{', '.join(f'{y:g}' for y in bad)} not found in Opsight's numbers. Treat as unverified.")
                except Exception as e:
                    st.error(f"Could not read the pilot file: {e}")

# ============================ ASK AI ============================
if TAB == "Ask AI":
    st.caption("Ask anything about the data in view. Answers use only Opsight's numbers; any number the AI makes up gets flagged.")
    if not ss.chat:
        st.caption("Try: Why is P90 so high? · Which operator loses the most time? · What should we fix first?")
    for role, text in ss.chat:
        with st.chat_message(role):
            st.markdown(text)
    q = st.chat_input("Ask about your process")
    if q:
        with st.chat_message("user"):
            st.markdown(q)
        with st.chat_message("assistant"), st.spinner("Thinking..."):
            ans, used_ai, bad = ai_helper.ask(q, FACTS, ss.chat, ai_helper.get_key())
            if bad:
                ans += f"\n\n:orange[Check: {', '.join(f'{x:g}' for x in bad)} not found in Opsight's numbers. Treat as unverified.]"
            st.markdown(ans)
        ss.chat += [("user", q), ("assistant", ans)]
    if ss.chat:
        st.button("Clear chat", on_click=lambda: ss.update(chat=[]), key="clear_chat")

if TAB == "What-if":                          # the fixes on screen become facts too
    FACTS.update({"Fixes on (cut %)": {k: f"{v * 100:.0f}%" for k, v in cuts.items()} or {"none": "0%"},
                  "Extra batches after fixes": after["Extra batches"], "Downtime minutes after fixes": round(float(after["Downtime min"])),
                  "P90 cycle min after fixes": after["P90 cycle"], "Bottleneck after fixes": after["Top step"],
                  "Idle wages now ₹ (assumed A17)": round(float(now)), "Idle wages after fixes ₹": round(float(then))})


@st.dialog("What this page means")
def info_dialog(page):
    with st.spinner("Reading the numbers..."):
        text, used_ai, bad = ai_helper.explain(page, FACTS, ai_helper.get_key())
    st.markdown(text)
    if bad:
        st.warning(f"{', '.join(f'{x:g}' for x in bad)} not found in Opsight's numbers. Treat as unverified.")
    st.caption(("AI summary" if used_ai else "Template") + f" · from {len(b)} cases in view · numbers come from the engine, not the AI")


if ss.pop("open_info", False):
    info_dialog(TAB)


@st.dialog("Executive summary", width="large")
def sum_dialog():
    with st.spinner("Writing the summary..."):
        text, used_ai, bad = ai_helper.summary_report(FACTS, ai_helper.get_key())
    st.markdown(text)
    if bad:
        st.warning(f"{', '.join(f'{y:g}' for y in bad)} not found in Opsight's numbers. Treat as unverified.")
    st.download_button("Download summary (.md)", text, "opsight_summary.md", "text/markdown", icon=":material/download:")
    st.caption(("AI summary" if used_ai else "Template") + f" · {len(b)} cases in view · numbers from the engine")


if ss.pop("open_sum", False):
    sum_dialog()

ui.foot(f"{split_label(b)} · Hypothesis until a 2-week pilot · "
        + ("cut % sourced (A14 v2) · step mapping assumed (A8) · " if DEMO else
           "your data · cut % assumed 30/20/10 · KPI limits = your data's thirds (assumed) · ")
        + "wages only, real loss needs profit per batch")