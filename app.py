"""app.py - Opsight dashboard (the look comes from ui.py)
Run:  streamlit run app.py
Data comes from combined.py, all maths from engine.py (unchanged). This file only decides what to show.
"""
import pandas as pd
import plotly.express as px
import streamlit as st
import ai_helper
from combined import load, split_label
from engine import FIXES, CASES, apply_fixes, summary, idle_cost, generic_fixes
from combined import CAUSE_STEP
import dataset
import ui

st.set_page_config(page_title=ui.APP_NAME, page_icon=ui.ICON, layout="wide")
ui.inject()


def _get_secret(name):
    try:
        return st.secrets.get(name)
    except Exception:
        return None


ss = st.session_state
ss.setdefault("page", "home")            # "home" or "dash"
ss.setdefault("tab", "Overview")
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
def get_file(raw, name):
    return dataset.read(raw, name)


def match_columns(df, ds):
    """Column matching screen: Opsight guesses, the user confirms. Stops the page until 'Use this data'."""
    g = dataset.guess(df)
    ui.header("Your data", "Match your columns.", f"{len(df)} rows, {len(df.columns)} columns.",
              "I guessed each one. Fix anything wrong, then press Use this data.")
    st.dataframe(df.head(5), hide_index=True, width="stretch")
    cols = [dataset.NONE] + list(df.columns)
    roles, left, right = {}, *st.columns(2)
    for i, (role, (label, _)) in enumerate(dataset.ROLES.items()):
        pre = g["roles"].get(role)
        roles[role] = (left if i % 2 == 0 else right).selectbox(
            label, cols, index=cols.index(pre) if pre in cols else 0, key=f"r_{role}_{ds}")
    numeric = [c for c in df.columns if pd.to_numeric(df[c], errors="coerce").notna().mean() > 0.9]
    picked = set(roles.values())
    cause_cols = st.multiselect("Delay-cause columns (minutes lost to each cause)", numeric,
                                default=[c for c in g["causes"] if c in numeric and c not in picked], key=f"cc_{ds}")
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
with st.sidebar.expander("Data source", expanded=False):
    src = st.radio("Data", ["Demo (soda line)", "My file"], key="src", label_visibility="collapsed")
    up = st.file_uploader("CSV or Excel, one row per case", type=["csv", "xlsx", "xls"], key="upload") if src == "My file" else None
    if up is not None and ss.get("mapped"):
        st.button("Change column matching", on_click=lambda: ss.update(mapped=None), key="rematch")

warnings = []
if src == "My file":
    if up is None:
        ui.header("Your data", "Upload a file.", "", "Open Data source in the sidebar and drop a CSV or Excel file. One row = one case.")
        st.stop()
    raw_df = get_file(up.getvalue(), up.name)
    ds = f"{up.name}-{len(raw_df)}-{len(raw_df.columns)}"
    if ss.get("mapped") != ds:
        match_columns(raw_df, ds)
    batches, causes, factors, warnings = dataset.build(raw_df, ss.roles, ss.cause_cols)
    STEP_MAP, FIX_LIST, DEMO = ss.cause_step, generic_fixes(causes.columns), False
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
    ui.header("No data")