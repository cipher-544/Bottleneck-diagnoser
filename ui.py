"""ui.py - the LOOK of the app (dark, glowing, frosted glass, animated)
app.py = what to show, ui.py = how it looks. Animations are pure CSS, so they replay when a number changes.
"""
import streamlit as st

import base64
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageChops

# ---------- brand ----------
APP_NAME = "Opsight"
TAGLINE = "Find the bottleneck. Fix what matters."
LOGO_FILE = sorted((Path(__file__).parent / "assets").glob("*.png"))[0]   # the logo PNG in assets/ (any name)


def _see_through(im):
    """Black background -> clear, bright logo -> solid, so it sits on any dark page."""
    im = im.convert("RGB")
    r, g, b = im.split()
    a = ImageChops.lighter(ImageChops.lighter(r, g), b)               # brightness of each pixel
    a = a.point(lambda v: 0 if v < 28 else min(255, int((v - 28) * 1.6)))
    im.putalpha(a)
    return im


_full = Image.open(LOGO_FILE)
_W, _H = _full.size


def _box(l, t, r, b):
    """Crop box measured on the 1672 x 941 logo, scaled to the real size."""
    return (int(l * _W / 1672), int(t * _H / 941), int(r * _W / 1672), int(b * _H / 941))


ICON = _see_through(_full.crop(_box(305, 300, 600, 595))).resize((128, 128), Image.LANCZOS)    # ring only, square (tab icon)
_word = _see_through(_full.crop(_box(300, 310, 1415, 580))).resize((452, 109), Image.LANCZOS)  # ring + "Opsight"
_buf = BytesIO()
_word.save(_buf, format="PNG")
LOGO_HTML = (f'<img src="data:image/png;base64,{base64.b64encode(_buf.getvalue()).decode()}" '
             f'alt="{APP_NAME}" style="width:100%;max-width:220px">')

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600&display=swap');
@property --n { syntax: '<integer>'; initial-value: 0; inherits: false; }
html, body, .stApp, [class*="st-"] { font-family: 'Outfit', sans-serif; }
.stApp { background: #05070f; color: #e8ecff; }
header[data-testid="stHeader"] { background: transparent; }
.orbs { position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; }
.orbs span { position: absolute; border-radius: 50%; filter: blur(80px); opacity: .55; animation: drift 18s ease-in-out infinite alternate; }
.orbs span:nth-child(1) { width: 560px; height: 460px; background: #2f5bff; top: -220px; left: 35%; }
.orbs span:nth-child(2) { width: 420px; height: 420px; background: #1b3dff; bottom: -180px; right: -80px; animation-duration: 22s; }
.orbs span:nth-child(3) { width: 300px; height: 300px; background: #6a4dff; top: 45%; left: 18%; opacity: .25; animation-duration: 26s; }
@keyframes drift { 0% { transform: translate(0,0) scale(1); } 50% { transform: translate(60px,40px) scale(1.12); } 100% { transform: translate(-50px,20px) scale(.95); } }
[data-testid="stMain"], [data-testid="stSidebar"] { position: relative; z-index: 1; }
.glass, [data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
  background: linear-gradient(135deg, rgba(255,255,255,.10), rgba(255,255,255,.03)) !important;
  backdrop-filter: blur(24px) saturate(170%); -webkit-backdrop-filter: blur(24px) saturate(170%);
  border: 1px solid rgba(255,255,255,.13) !important; border-radius: 20px !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.14), 0 24px 60px rgba(0,0,0,.45); }
.glass { position: relative; overflow: hidden; padding: 18px 20px; animation: fadeUp .9s cubic-bezier(.2,.8,.2,1) both; animation-delay: var(--d, 0s); }
.glass::before { content: ""; position: absolute; top: 0; left: -60%; width: 40%; height: 100%;
  background: linear-gradient(100deg, transparent, rgba(255,255,255,.08), transparent); animation: sheen 6s ease-in-out infinite; }
.glass:hover { transform: translateY(-3px); transition: transform .35s ease; border-color: rgba(125,149,255,.45) !important; }
@keyframes sheen { 0%, 70% { left: -60%; } 100% { left: 130%; } }
@keyframes fadeUp { from { opacity: 0; transform: translateY(22px) scale(.98); filter: blur(6px); } to { opacity: 1; transform: none; filter: none; } }
[data-testid="stSidebar"] { background: rgba(8,11,24,.55) !important; backdrop-filter: blur(28px) saturate(160%); border-right: 1px solid rgba(255,255,255,.08); }
[data-baseweb="tag"] { background: rgba(47,86,255,.20) !important; border: 1px solid rgba(110,135,255,.5); border-radius: 20px !important; }
[data-baseweb="select"] > div { background: rgba(255,255,255,.04) !important; border-color: rgba(255,255,255,.12) !important; border-radius: 14px !important; }
[role="slider"] { background: #fff !important; box-shadow: 0 0 14px #6d88ff !important; }
[data-baseweb="tab-list"], [role="tablist"] { gap: 6px; background: rgba(255,255,255,.05); backdrop-filter: blur(20px);
  border: 1px solid rgba(255,255,255,.10); border-radius: 30px; padding: 5px; width: max-content; }
[data-baseweb="tab"], button[role="tab"] { border-radius: 24px !important; padding: 8px 18px !important; color: #8a93bd !important; transition: all .35s cubic-bezier(.2,.8,.2,1); }
[data-baseweb="tab"][aria-selected="true"], button[role="tab"][aria-selected="true"] { background: #fff !important; color: #05070f !important; }
button[role="tab"][aria-selected="true"] p { color: #05070f !important; }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none !important; }
[data-baseweb="tab-panel"] { animation: fadeUp .6s cubic-bezier(.2,.8,.2,1) both; }
.eyebrow { font-size: 11px; letter-spacing: 2.2px; color: #7d95ff; text-transform: uppercase; display: flex; gap: 8px; align-items: center; }
.dot { width: 7px; height: 7px; border-radius: 50%; background: #6d88ff; box-shadow: 0 0 10px #6d88ff; animation: pulse 2.4s ease-in-out infinite; }
@keyframes pulse { 50% { box-shadow: 0 0 22px #8aa0ff; transform: scale(1.3); } }
.h1 { font-size: 46px; font-weight: 400; letter-spacing: -.5px; margin: 6px 0 2px; line-height: 1.1; animation: fadeUp 1s cubic-bezier(.2,.8,.2,1) both; }
.h1 span { color: #5d6690; }
.sub { color: #6f78a0; font-size: 14px; margin-bottom: 18px; }
.lbl { font-size: 10.5px; letter-spacing: 1.5px; color: #6f78a0; text-transform: uppercase; }
.val { font-size: 32px; font-weight: 400; margin-top: 6px; }
.val small { font-size: 14px; color: #6f78a0; margin-left: 4px; }
.pill { display: inline-flex; align-items: center; gap: 6px; font-size: 11px; margin-top: 8px; padding: 3px 10px; border-radius: 12px; }
.pill i { width: 6px; height: 6px; border-radius: 50%; background: currentColor; box-shadow: 0 0 8px currentColor; }
.green { background: rgba(46,229,157,.12); color: #5ff0b4; } .amber { background: rgba(255,176,46,.12); color: #ffbf5a; }
.red { background: rgba(255,77,106,.12); color: #ff7a8f; } .blue { background: rgba(91,124,255,.15); color: #9fb2ff; }
.grid { display: grid; gap: 14px; }
.count { --n: var(--to); animation: countUp 1.8s cubic-bezier(.2,.8,.2,1) forwards; counter-reset: n var(--n); }
.count::after { content: counter(n); }
@keyframes countUp { from { --n: 0; } to { --n: var(--to); } }
.bar { display: flex; align-items: center; gap: 10px; margin: 10px 0; font-size: 13px; color: #b8c0e6; }
.bar .n { width: 128px; flex-shrink: 0; }
.bar .track { flex: 1; }
.bar .b { height: 10px; border-radius: 6px; width: var(--w); background: linear-gradient(90deg, #2a4dff, #8aa0ff);
  box-shadow: 0 0 16px rgba(63,99,255,.55); animation: grow 1.2s cubic-bezier(.2,.8,.2,1) both; animation-delay: var(--d); }
.bar.dim .b { background: rgba(255,255,255,.12); box-shadow: none; }
.bar .m { color: #6f78a0; width: 46px; text-align: right; }
@keyframes grow { from { width: 0; } }
.dial circle.p { animation: dial 2s cubic-bezier(.2,.8,.2,1) both; filter: drop-shadow(0 0 8px #5574ff); }
@keyframes dial { from { stroke-dashoffset: 578; } }
.foot { color: #4f5780; font-size: 11.5px; margin-top: 18px; }
/* fix: icon names showing as text (keyboard_double_arrow_left) */
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }
/* left panel: compact, small uppercase labels, small chips */
[data-testid="stSidebarContent"] { overflow-x: hidden; padding: 0 8px; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { font-size: 10.5px !important; letter-spacing: 1.6px; text-transform: uppercase; color: #7d95ff !important; }
[data-testid="stSidebar"] [data-baseweb="tag"] { height: 24px !important; margin: 2px 3px !important; padding: 0 4px 0 9px !important; }
[data-testid="stSidebar"] [data-baseweb="tag"] span { font-size: 12px !important; }
[data-testid="stSidebar"] [data-baseweb="select"] > div { min-height: 38px; padding: 3px 2px !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 10px; }
/* tabs: one wide pill bar, each tab gets equal space */
[data-testid="stTabs"] [role="tablist"] { width: 100% !important; display: flex !important; gap: 6px; background: rgba(255,255,255,.05) !important;
  border: 1px solid rgba(255,255,255,.10); border-radius: 30px; padding: 6px !important; }
[data-testid="stTabs"] button[role="tab"] { flex: 1 1 0; justify-content: center; padding: 12px 20px !important; border-radius: 24px !important; background: transparent; }
[data-testid="stTabs"] button[role="tab"] p { font-size: 15px !important; font-weight: 500; color: #b8c0e6 !important; }
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { background: #fff !important; box-shadow: 0 0 24px rgba(109,136,255,.45); }
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p { color: #05070f !important; }
</style>
<div class="orbs"><span></span><span></span><span></span></div>
"""


def _h(html, where=st):
    """Draw raw HTML/CSS (st.markdown keeps <style> and <svg>; st.html strips them)."""
    where.markdown(html.replace("\n", " "), unsafe_allow_html=True)


def inject():
    _h(CSS)


def num(value, decimals=0):
    """A number that counts up. 16.5 -> '16' counts up, '.5' stays."""
    whole = int(abs(value))
    sign = "-" if value < 0 else ""
    frac = f"{abs(value):.{decimals}f}".split(".")[1] if decimals else ""
    return f'{sign}<span class="count" style="--to:{whole}"></span>{"." + frac if frac else ""}'


def sidebar_brand():
    _h(f'<div style="margin:4px 0 6px">{LOGO_HTML}</div>'
       f'<div style="color:#6f78a0;font-size:12px">{TAGLINE}</div>', st.sidebar)


def header(eyebrow, title, grey, sub):
    _h(f'<div class="eyebrow"><div class="dot"></div>{eyebrow}</div>'
       f'<div class="h1">{title} <span>{grey}</span></div><div class="sub">{sub}</div>')


def kpi_row(cards):
    """cards: list of dict(label, value, dec, pre, unit, color, note)."""
    html = "".join(
        f'<div class="glass" style="--d:{i * 0.12}s"><div class="lbl">{c["label"]}</div>'
        f'<div class="val">{c.get("pre", "")}{num(c["value"], c.get("dec", 0))}<small>{c.get("unit", "")}</small></div>'
        f'<div class="pill {c["color"]}"><i></i>{c["note"]}</div></div>' for i, c in enumerate(cards))
    _h(f'<div class="grid" style="grid-template-columns:repeat({len(cards)},1fr)">{html}</div>')


def dial(pct, label, note, d=0.2):
    off = 578 * (1 - pct / 100)
    return (f'<div class="glass" style="--d:{d}s;text-align:center;height:100%;'
            f'background:radial-gradient(circle at 50% 0%,rgba(47,86,255,.35),transparent 65%)">'
            f'<svg class="dial" width="210" height="210" viewBox="0 0 230 230" style="margin-top:6px">'
            f'<defs><linearGradient id="gr"><stop offset="0" stop-color="#2a4dff"/><stop offset="1" stop-color="#9fb2ff"/></linearGradient></defs>'
            f'<circle cx="115" cy="115" r="92" fill="none" stroke="rgba(255,255,255,.07)" stroke-width="10"/>'
            f'<circle class="p" cx="115" cy="115" r="92" fill="none" stroke="url(#gr)" stroke-width="10" stroke-linecap="round"'
            f' stroke-dasharray="578" style="stroke-dashoffset:{off:.0f}" transform="rotate(-90 115 115)"/>'
            f'<text x="115" y="120" text-anchor="middle" fill="#fff" font-size="48" font-weight="300" font-family="Outfit, sans-serif">{pct:.1f}%</text>'
            f'<text x="115" y="148" text-anchor="middle" fill="#7d95ff" font-size="13" font-family="Outfit, sans-serif">{label}</text></svg>'
            f'<div style="color:#6f78a0;font-size:12px">{note}</div></div>')


def bars(title, right, rows, top=3, d=0.3):
    """rows: list of (name, minutes). Top ones glow, rest grey."""
    mx = max(v for _, v in rows) or 1
    body = "".join(
        f'<div class="bar {"" if i < top else "dim"}"><span class="n">{n}</span>'
        f'<span class="track"><div class="b" style="--w:{100 * v / mx:.0f}%;--d:{d + 0.08 * i:.2f}s"></div></span>'
        f'<span class="m">{v:.0f}</span></div>' for i, (n, v) in enumerate(rows))
    return (f'<div class="glass" style="--d:{d}s;height:100%"><div class="lbl" style="display:flex;justify-content:space-between">'
            f'<span>{title}</span><span>{right}</span></div>{body}</div>')


def big_result(label, value, dec, note, sub, d=0.4):
    return (f'<div class="glass" style="--d:{d}s;height:100%;background:radial-gradient(circle at 70% 20%,rgba(53,86,255,.35),'
            f'transparent 60%)"><div class="lbl">{label}</div>'
            f'<div style="font-size:52px;font-weight:300;margin-top:4px">+{num(value, dec)}</div>'
            f'<div class="pill blue"><i></i>{note}</div><div style="color:#8a93bd;font-size:13px;margin-top:12px">{sub}</div></div>')


def row(*blocks, cols="1fr 1fr 1fr"):
    _h(f'<div class="grid" style="grid-template-columns:{cols};margin-top:14px;align-items:stretch">{"".join(blocks)}</div>')


def foot(text):
    _h(f'<div class="foot">{text}</div>')


def dark(fig, h=420):
    """Plotly chart that matches the theme."""
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Outfit", color="#b8c0e6"), height=h, margin=dict(l=10, r=10, t=50, b=10),
                      colorway=["#5b7cff", "#9fb2ff", "#2a4dff"], transition_duration=600)
    fig.update_xaxes(gridcolor="rgba(255,255,255,.06)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.06)")
    return fig