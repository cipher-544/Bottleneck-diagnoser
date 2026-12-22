"""ui.py - the LOOK of Opsight (dark, glowing, frosted glass, animated)
app.py = what to show, ui.py = how it looks. Animations are pure CSS/SVG, so they replay when a number changes.
The real logo PNG in assets/ is used for the tab icon, the sidebar logo and the intro animation.
"""
import base64
import html as _html
import math
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image, ImageChops

# ---------- brand ----------
APP_NAME = "Opsight"
TAGLINE = "Any process. One bottleneck. The right fix."
_ASSETS = sorted((Path(__file__).parent / "assets").glob("*.png"))
LOGO_FILE = next((p for p in _ASSETS if "logo" in p.name.lower()), _ASSETS[0])   # the logo PNG in assets/


def _see_through(im):
    """Black background -> clear, bright logo -> solid, so it sits on any dark page."""
    im = im.convert("RGB")
    r, g, b = im.split()
    a = ImageChops.lighter(ImageChops.lighter(r, g), b)
    a = a.point(lambda v: 0 if v < 28 else min(255, int((v - 28) * 1.6)))
    im.putalpha(a)
    return im


_full = Image.open(LOGO_FILE)
_W, _H = _full.size


def _box(l, t, r, b):
    """Crop box measured on the 1672 x 941 logo, scaled to the real size."""
    return (int(l * _W / 1672), int(t * _H / 941), int(r * _W / 1672), int(b * _H / 941))


def _b64(im, fmt="PNG", **kw):
    buf = BytesIO()
    im.save(buf, format=fmt, **kw)
    return base64.b64encode(buf.getvalue()).decode()


ICON = _see_through(_full.crop(_box(305, 300, 600, 595))).resize((128, 128), Image.LANCZOS)     # ring only (tab icon)
_word = _see_through(_full.crop(_box(300, 310, 1415, 580))).resize((452, 109), Image.LANCZOS)   # ring + "Opsight"
LOGO_HTML = (f'<img src="data:image/png;base64,{_b64(_word)}" alt="{APP_NAME}" style="width:100%;max-width:220px">')
_SPLASH_W = min(_W, 2400)                                   # never upscale: upscaling is what made it look soft/broken
_splash = _full.convert("RGB")
if _SPLASH_W < _W:
    _splash = _splash.resize((_SPLASH_W, int(_SPLASH_W * _H / _W)), Image.LANCZOS)
SPLASH_SRC = "data:image/png;base64," + _b64(_splash, "PNG", optimize=True)   # PNG, not JPEG: no blocky pixels in the glow

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600&display=swap');
@property --n { syntax: '<integer>'; initial-value: 0; inherits: false; }
html, body, .stApp, [class*="st-"] { font-family: 'Outfit', sans-serif; }
.stApp { background: #05070f; color: #e8ecff; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] { padding-top: 2.2rem; max-width: 1400px; }
.orbs { position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; }
.orbs span { position: absolute; border-radius: 50%; filter: blur(90px); opacity: .35; }
.orbs span:nth-child(1) { width: 560px; height: 460px; background: #2f5bff; top: -220px; left: 35%; }
.orbs span:nth-child(2) { width: 420px; height: 420px; background: #1b3dff; bottom: -180px; right: -80px; animation-duration: 22s; }
.orbs span:nth-child(3) { width: 300px; height: 300px; background: #6a4dff; top: 45%; left: 18%; opacity: .25; animation-duration: 26s; }
@keyframes drift { 0% { transform: translate(0,0) scale(1); } 50% { transform: translate(60px,40px) scale(1.12); } 100% { transform: translate(-50px,20px) scale(.95); } }
[data-testid="stMain"], [data-testid="stSidebar"] { position: relative; z-index: 1; }
.glass, [data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
  background: radial-gradient(120% 70% at 50% -25%, rgba(47,91,255,.20), transparent 62%), #0a0d1b !important;
  border: 1px solid rgba(255,255,255,.07) !important; border-radius: 22px !important;
  box-shadow: 0 20px 50px rgba(0,0,0,.45); }
.glass { position: relative; overflow: hidden; padding: 18px 20px; transform-origin: 50% 100%;
  animation: tiltIn .9s cubic-bezier(.2,.8,.2,1) var(--d, 0s) backwards; }
@keyframes tiltIn { from { opacity: 0; transform: perspective(900px) rotateX(16deg) translateY(26px); } to { opacity: 1; transform: none; } }
/* focus mode: the card you hover gets an orbiting light on its border, lifts and brightens; its neighbours step back */
@property --ang { syntax: '<angle>'; initial-value: 0deg; inherits: false; }
.glass::before { content: ""; position: absolute; inset: 0; border-radius: inherit; padding: 1.5px; pointer-events: none; opacity: 0;
  background: conic-gradient(from var(--ang), transparent 0deg 250deg, rgba(91,124,255,.55) 320deg, #fff 350deg, transparent 360deg);
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude;
  transition: opacity .35s ease; }
.glass::after { content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; opacity: 0; transition: opacity .4s ease;
  background: radial-gradient(90% 60% at 50% -10%, rgba(91,124,255,.22), transparent 70%); }
.glass:hover::before { opacity: 1; animation: orbit 2.4s linear infinite; }
.glass:hover::after { opacity: 1; }
@keyframes orbit { to { --ang: 360deg; } }
.grid > .glass { transition: transform .45s cubic-bezier(.2,.8,.2,1), opacity .4s ease, filter .4s ease, box-shadow .45s ease; }
.grid > .glass:hover { transform: translateY(-6px) scale(1.015); box-shadow: 0 0 0 1px rgba(125,149,255,.25), 0 22px 60px rgba(47,91,255,.22), 0 20px 50px rgba(0,0,0,.5); z-index: 2; }
.grid:has(> .glass:hover) > .glass:not(:hover) { opacity: .5; filter: saturate(.55) brightness(.85); transform: scale(.985); }
@keyframes fadeUp { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: none; } }
.eyebrow { font-size: 11px; letter-spacing: 2.2px; color: #7d95ff; text-transform: uppercase; display: flex; gap: 8px; align-items: center; }
.dot { width: 7px; height: 7px; border-radius: 50%; background: #6d88ff; box-shadow: 0 0 10px #6d88ff; animation: pulse 2.4s ease-in-out infinite; }
@keyframes pulse { 50% { box-shadow: 0 0 22px #8aa0ff; transform: scale(1.3); } }
.h1 { font-size: 42px; font-weight: 300; letter-spacing: -.8px; margin: 8px 0 6px; line-height: 1.1; animation: fadeUp 1s cubic-bezier(.2,.8,.2,1) both; }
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
.bar { display: flex; align-items: center; gap: 10px; margin: 11px 0; font-size: 13px; color: #b8c0e6; }
.bar .n { width: 118px; flex-shrink: 0; } .bar .track { flex: 1; }
.bar .b { height: 10px; border-radius: 6px; width: var(--w); background: linear-gradient(90deg, #2a4dff, #8aa0ff);
  box-shadow: 0 0 16px rgba(63,99,255,.55); animation: grow 1.2s cubic-bezier(.2,.8,.2,1) both; animation-delay: var(--d); }
.bar.dim .b { background: rgba(255,255,255,.14); box-shadow: none; }
.bar .m { color: #6f78a0; width: 46px; text-align: right; }
@keyframes grow { from { width: 0; } }
.foot { color: #4f5780; font-size: 11.5px; margin-top: 18px; }
.leg { display: flex; justify-content: space-between; align-items: center; font-size: 12.5px; color: #b8c0e6; margin-top: 9px; }
.leg i { display: inline-block; width: 8px; height: 8px; border-radius: 3px; margin-right: 8px; } .leg b { font-weight: 400; color: #fff; }
.spark { position: absolute; right: 18px; top: 46px; width: 76px; height: 30px; }
.spark path { fill: none; stroke-width: 2; stroke-linecap: round; stroke-dasharray: 200; stroke-dashoffset: 200; animation: draw 1.8s ease .6s forwards; }
@keyframes draw { to { stroke-dashoffset: 0; } }
.cell { animation: cellin .5s cubic-bezier(.2,1.5,.4,1) both; animation-delay: var(--d); transform-box: fill-box; transform-origin: center; }
@keyframes cellin { from { transform: scale(0); opacity: 0; } }
.band { animation: reveal 1.8s cubic-bezier(.4,0,.2,1) .5s both; }
@keyframes reveal { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0 0 0 0); } }
.line { stroke-dasharray: 1600; stroke-dashoffset: 1600; animation: draw3 2s cubic-bezier(.4,0,.2,1) .5s forwards; }
@keyframes draw3 { to { stroke-dashoffset: 0; } }
.tick { animation: tk .25s ease both; animation-delay: var(--d); transform-box: fill-box; transform-origin: center; }
@keyframes tk { from { opacity: 0; transform: scale(.6); } }
.pingd { animation: pd 2s ease-out infinite; transform-box: fill-box; transform-origin: center; }
@keyframes pd { 0% { transform: scale(1); opacity: .8; } 100% { transform: scale(3); opacity: 0; } }
.av { width: 40px; height: 40px; border-radius: 50%; background: linear-gradient(135deg, #2a4dff, #9fb2ff); display: flex; align-items: center; justify-content: center; font-size: 16px; font-weight: 500; box-shadow: 0 0 18px rgba(91,124,255,.5); }
.opc { display: flex; gap: 12px; align-items: center; }
.call { display: flex; gap: 12px; align-items: center; font-size: 14px; color: #cfd8ff; background: rgba(91,124,255,.12);
  border: 1px solid rgba(125,149,255,.35); border-radius: 16px; padding: 12px 16px; margin: 14px 0; }
table.heat { width: 100%; border-collapse: separate; border-spacing: 0 0; font-size: 13px; }
.heat th { font-weight: 500; font-size: 10.5px; letter-spacing: 1.3px; text-transform: uppercase; color: #7d95ff; padding: 8px 6px; text-align: center; }
.heat td { padding: 4px; } .heat td:first-child { color: #fff; font-size: 14px; padding-right: 14px; }
.heat .c { text-align: center; padding: 12px 0; border-radius: 10px; color: #fff; animation: cellin .5s cubic-bezier(.2,1.5,.4,1) both; animation-delay: var(--d); }
/* ---- Streamlit widgets ---- */
[data-testid="stSidebar"] { background: #070a16 !important; border-right: 1px solid rgba(255,255,255,.06); }
[data-testid="stSidebarContent"] { overflow-x: hidden; padding: 0 8px; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { font-size: 10.5px !important; letter-spacing: 1.6px; text-transform: uppercase; color: #7d95ff !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 14px; }
[data-testid="stSidebar"] [data-baseweb="select"] > div { min-height: 38px; background: rgba(255,255,255,.04) !important; border-color: rgba(255,255,255,.12) !important; border-radius: 14px !important; }
[data-baseweb="tag"] { background: rgba(47,86,255,.20) !important; border: 1px solid rgba(110,135,255,.5); border-radius: 20px !important; }
[data-baseweb="select"] > div { background: rgba(255,255,255,.04) !important; border-color: rgba(255,255,255,.12) !important; border-radius: 14px !important; }
[role="slider"] { background: #fff !important; box-shadow: 0 0 14px #6d88ff !important; }
/* chips (st.pills) */
button[data-testid="stBaseButton-pills"], button[data-testid="stBaseButton-pillsActive"] { border-radius: 16px !important; padding: 2px 12px !important; min-height: 30px; font-size: 12.5px; transition: all .25s ease; }
button[data-testid="stBaseButton-pills"] { background: transparent !important; border: 1px solid rgba(255,255,255,.12) !important; color: #8a93bd !important; }
button[data-testid="stBaseButton-pillsActive"] { background: rgba(91,124,255,.22) !important; border: 1px solid rgba(125,149,255,.55) !important; color: #fff !important; box-shadow: 0 0 14px rgba(91,124,255,.25); }
/* buttons */
button[data-testid="stBaseButton-primary"] { background: #fff !important; color: #05070f !important; border: 0 !important; border-radius: 30px !important; padding: 8px 26px !important; font-weight: 500; box-shadow: 0 0 34px rgba(109,136,255,.55); }
button[data-testid="stBaseButton-primary"] p { color: #05070f !important; font-size: 15px; }
button[data-testid="stBaseButton-secondary"] { background: rgba(255,255,255,.06) !important; border: 1px solid rgba(255,255,255,.18) !important; color: #e8ecff !important; border-radius: 30px !important; padding: 8px 24px !important; }
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] { padding: 2px 14px !important; min-height: 30px; font-size: 12px; }
/* radio -> segmented control */
[data-testid="stRadio"] [role="radiogroup"] { gap: 2px; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.10); border-radius: 20px; padding: 4px; width: max-content; }
[data-testid="stRadio"] label[data-baseweb="radio"] { padding: 5px 14px; border-radius: 16px; margin: 0; }
[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child { display: none; }
[data-testid="stRadio"] label[data-baseweb="radio"] p { font-size: 12.5px; color: #8a93bd; }
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) { background: #fff; }
[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p { color: #05070f; font-weight: 500; }
/* tabs: one wide pill bar (selectors cover old and new Streamlit) */
[data-baseweb="tab-list"], [role="tablist"] { width: 100% !important; display: flex !important; gap: 6px !important; background: rgba(255,255,255,.05) !important;
  border: 1px solid rgba(255,255,255,.10) !important; border-radius: 30px !important; padding: 6px !important; margin-bottom: 14px; }
[data-baseweb="tab-list"] [data-baseweb="tab"], [role="tablist"] [role="tab"] { flex: 1 1 0 !important; justify-content: center !important; padding: 12px 20px !important;
  border-radius: 24px !important; background: transparent !important; height: auto !important; transition: all .35s cubic-bezier(.2,.8,.2,1); }
[data-baseweb="tab-list"] [data-baseweb="tab"] *, [role="tablist"] [role="tab"] * { font-size: 15px !important; font-weight: 500 !important; color: #b8c0e6 !important; }
[data-baseweb="tab-list"] [aria-selected="true"], [role="tablist"] [aria-selected="true"] { background: #fff !important; box-shadow: 0 0 24px rgba(109,136,255,.45); }
[data-baseweb="tab-list"] [aria-selected="true"] *, [role="tablist"] [aria-selected="true"] * { color: #05070f !important; }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none !important; }
[data-baseweb="tab-panel"] { animation: fadeUp .6s cubic-bezier(.2,.8,.2,1) both; }
/* ---- sidebar: brand, nav, filter card ---- */
.sb-tag { color: #8a93bd; font-size: 12px; margin: -2px 0 14px 2px; }
[data-testid="stSidebar"] [class*="st-key-nav_"] button { width: 100%; justify-content: flex-start !important; gap: 12px; background: transparent !important;
  border: 1px solid transparent !important; border-radius: 14px !important; padding: 10px 14px !important; min-height: 46px; box-shadow: none !important; transition: all .25s ease; }
[data-testid="stSidebar"] [class*="st-key-nav_"] button p { font-size: 15px !important; color: #c9d0f2 !important; font-weight: 400; }
[data-testid="stSidebar"] [class*="st-key-nav_"] button [data-testid="stIconMaterial"] { color: #aab3dc; font-size: 20px; }
[data-testid="stSidebar"] [class*="st-key-nav_"] button:hover { background: rgba(255,255,255,.05) !important; }
[data-testid="stSidebar"] [class*="st-key-nav_"] { position: relative; }
[data-testid="stSidebar"] .stExpander details { background: radial-gradient(120% 60% at 50% -20%, rgba(47,91,255,.16), transparent 60%), #0a0d1b !important;
  border: 1px solid rgba(255,255,255,.13) !important; border-radius: 16px !important; box-shadow: inset 0 1px 0 rgba(255,255,255,.08); }
[data-testid="stSidebar"] .stExpander summary { padding: 14px 16px !important; border-bottom: 1px solid rgba(255,255,255,.08); }
[data-testid="stSidebar"] .stExpander summary p { font-size: 15px !important; font-weight: 500; color: #fff !important; }
[data-testid="stSidebar"] .stExpander [data-testid="stWidgetLabel"] p { text-transform: none !important; letter-spacing: 0 !important; font-size: 12.5px !important; color: #8a93bd !important; }
[data-testid="stSidebar"] .stExpander [data-testid="stVerticalBlock"] { gap: 12px; }
[data-testid="stSidebar"] button[data-testid="stBaseButton-pills"], [data-testid="stSidebar"] button[data-testid="stBaseButton-pillsActive"] { min-height: 32px; padding: 3px 13px !important; }
[data-testid="stSidebar"] button[data-testid="stBaseButton-pillsActive"] { background: linear-gradient(180deg, rgba(110,135,255,.38), rgba(70,90,200,.28)) !important; border-color: rgba(150,170,255,.6) !important; }
/* hide Deploy */
[data-testid="stAppDeployButton"], .stDeployButton { display: none !important; }
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }
/* ---- home page ---- */
.hero-h1 { font-size: 60px; font-weight: 300; line-height: 1.05; letter-spacing: -1.5px; margin: 14px 0 18px; animation: fadeUp 1s cubic-bezier(.2,.8,.2,1) both; }
.hero-h1 span { color: #5d6690; }
.lead { font-size: 17px; line-height: 1.6; color: #8a93bd; max-width: 540px; margin-bottom: 26px; }
.pipe { display: flex; align-items: center; justify-content: space-between; position: relative; height: 150px; margin-top: 34px; }
.node { width: 96px; height: 96px; border-radius: 24px; background: #0d1230; border: 1px solid rgba(255,255,255,.16); display: flex; flex-direction: column;
  align-items: center; justify-content: center; font-size: 12px; color: #b8c0e6; gap: 6px; position: relative; z-index: 2; }
.node b { font-size: 22px; font-weight: 300; color: #fff; }
.node.hot { border-color: rgba(255,122,143,.7); background: #2a0f1f; box-shadow: 0 0 40px rgba(255,77,106,.35); animation: hot 2.4s ease-in-out infinite; }
@keyframes hot { 50% { box-shadow: 0 0 64px rgba(255,77,106,.6); } }
.node em { position: absolute; top: -30px; font-style: normal; font-size: 10.5px; letter-spacing: 1.3px; text-transform: uppercase; color: #ff7a8f; }
.belt { position: absolute; left: 30px; right: 30px; top: 50%; height: 2px; background: rgba(255,255,255,.1); z-index: 1; }
.belt i { position: absolute; top: -3px; width: 8px; height: 8px; border-radius: 50%; background: #7d95ff; box-shadow: 0 0 10px #5574ff; animation: run var(--t) linear var(--s) infinite; opacity: 0; }
.belt i.w { background: #ffbf5a; box-shadow: 0 0 10px #ffbf5a; }
@keyframes run { 0% { left: 0; opacity: 0; } 10% { opacity: 1; } 90% { opacity: 1; } 100% { left: 100%; opacity: 0; } }
.step .n { font-size: 38px; font-weight: 200; color: #5574ff; line-height: 1; }
.step h3 { font-size: 19px; font-weight: 400; margin: 10px 0 6px; } .step p { font-size: 14px; color: #8a93bd; line-height: 1.55; margin: 0; }
table.t { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 12px; }
.t th { font-weight: 500; text-align: left; color: #7d95ff; font-size: 10.5px; letter-spacing: 1.4px; text-transform: uppercase; padding: 6px 10px; }
.t td { padding: 9px 10px; border-top: 1px solid rgba(255,255,255,.07); color: #b8c0e6; font-family: Consolas, monospace; font-size: 12.5px; }
.t td:last-child { font-family: 'Outfit', sans-serif; color: #6f78a0; }
.feat h4 { font-weight: 400; font-size: 16px; margin: 0 0 4px; } .feat p { font-size: 13px; color: #8a93bd; line-height: 1.5; margin: 0; }
.feat .i { width: 34px; height: 34px; border-radius: 11px; background: rgba(91,124,255,.16); border: 1px solid rgba(125,149,255,.35);
  display: flex; align-items: center; justify-content: center; margin-bottom: 10px; color: #9fb2ff; }
/* ---- intro (your logo, animated) ---- */
.intro { position: fixed; inset: 0; z-index: 999999; background: #000; display: flex; flex-direction: column; align-items: center; justify-content: center;
  animation: iout .9s cubic-bezier(.4,0,.2,1) 6.6s forwards; }
@keyframes iout { to { opacity: 0; visibility: hidden; transform: scale(1.05); filter: blur(10px); } }
.iwrap { position: relative; width: min(100vw, var(--fit), var(--maxw)); aspect-ratio: var(--ar); }
.icomet { opacity: 0; animation: iword .4s ease 3s forwards; }
.isplash { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; image-rendering: auto;
  backface-visibility: hidden; transform: translateZ(0); will-change: opacity, transform;
  -webkit-mask-image: linear-gradient(90deg, #000 0%, #000 44%, transparent 56%, transparent 100%); mask-image: linear-gradient(90deg, #000 0%, #000 44%, transparent 56%, transparent 100%);
  -webkit-mask-size: 260% 100%; mask-size: 260% 100%; -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;
  animation: ires 1.8s cubic-bezier(.2,.8,.2,1) .2s both, isweep 2.8s cubic-bezier(.5,0,.2,1) .4s both; }
@keyframes ires { from { opacity: 0; filter: blur(4px) brightness(1.2); transform: scale(1.03) translateZ(0); } to { opacity: 1; filter: none; transform: translateZ(0); } }
@keyframes isweep { from { -webkit-mask-position: 100% 0; mask-position: 100% 0; } to { -webkit-mask-position: 0 0; mask-position: 0 0; } }
.iorb { position: absolute; inset: 0; width: 100%; height: 100%; mix-blend-mode: screen; overflow: visible; }
.itrace { fill: none; stroke: #9fb2ff; stroke-width: 3; stroke-dasharray: 100; stroke-dashoffset: 100; opacity: 0;
  animation: itr 2.6s cubic-bezier(.5,0,.2,1) 1.2s forwards; filter: drop-shadow(0 0 8px #6d88ff); }
@keyframes itr { 0% { opacity: .9; stroke-dashoffset: 100; } 70% { opacity: .9; } 100% { opacity: 0; stroke-dashoffset: 0; } }
.ispk { transform-box: fill-box; transform-origin: center; opacity: 0; animation: itw 2.6s ease-in-out infinite; }
@keyframes itw { 0%, 100% { transform: scale(.4) rotate(0); opacity: 0; } 50% { transform: scale(1) rotate(45deg); opacity: 1; } }
.iping { fill: none; stroke: #7d95ff; stroke-width: 3; transform-box: fill-box; transform-origin: center; opacity: 0; animation: iping 2.8s ease-out 3s infinite; }
@keyframes iping { 0% { transform: scale(.55); opacity: .8; } 100% { transform: scale(1.7); opacity: 0; } }
.itag { position: absolute; left: 0; right: 0; bottom: 9%; justify-content: center; font-size: clamp(14px, 1.5vw, 22px); color: #9aa4d0; display: flex; gap: .45em; letter-spacing: .3px; }
.itag span { opacity: 0; transform: translateY(12px); animation: iword .8s ease forwards; animation-delay: calc(3.2s + var(--i) * .3s); }
.itag b { font-weight: 500; color: #fff; }
@keyframes iword { to { opacity: 1; transform: none; } }
</style>
<div class="orbs"><span></span><span></span><span></span></div>
"""

HIDE_SIDEBAR = ("<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl'],"
                "[data-testid='stExpandSidebarButton']{display:none !important}</style>")

# ---------- intro: the real logo + orbit tracing the ellipse found in the artwork ----------
_ORB = "M164 438 a692 184 0 1 0 1384 0 a692 184 0 1 0 -1384 0"
_STAR = "M0-30 C3-10 10-3 30 0 C10 3 3 10 0 30 C-3 10 -10 3 -30 0 C-10 -3 -3 -10 0 -30Z"
INTRO = f"""
<style>header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stSidebar"]{{animation:ihide 7.5s step-end both}}@keyframes ihide{{0%{{visibility:hidden}}100%{{visibility:visible}}}}</style>
<div class="intro"><div class="iwrap" style="--maxw:{_SPLASH_W}px;--ar:{_W} / {_H};--fit:{100 * _W / _H:.2f}vh">
 <img class="isplash" src="{SPLASH_SRC}" alt="{APP_NAME}">
 <svg class="iorb" viewBox="0 0 1672 941" xmlns="http://www.w3.org/2000/svg"><defs><filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter></defs>
  <g transform="rotate(-24 856 438)">
   <path id="orb" d="{_ORB}" fill="none"/>
   <ellipse class="itrace" cx="856" cy="438" rx="692" ry="184" pathLength="100"/>
   <g class="icomet"><circle r="7" fill="#fff"><animateMotion dur="6s" begin="3s" repeatCount="indefinite"><mpath href="#orb"/></animateMotion></circle>
      <circle r="16" fill="#7d95ff" filter="url(#gl)" opacity=".9"><animateMotion dur="6s" begin="3s" repeatCount="indefinite"><mpath href="#orb"/></animateMotion></circle>
      <circle r="5" fill="#9fb2ff" opacity=".7"><animateMotion dur="6s" begin="3.1s" repeatCount="indefinite"><mpath href="#orb"/></animateMotion></circle>
      <circle r="4" fill="#9fb2ff" opacity=".45"><animateMotion dur="6s" begin="3.2s" repeatCount="indefinite"><mpath href="#orb"/></animateMotion></circle>
      <circle r="3" fill="#9fb2ff" opacity=".25"><animateMotion dur="6s" begin="3.3s" repeatCount="indefinite"><mpath href="#orb"/></animateMotion></circle></g>
  </g>
  <circle class="iping" cx="455" cy="447" r="150"/>
  <g transform="translate(461 436)"><path class="ispk" d="{_STAR}" fill="#fff" style="animation-delay:2.6s;filter:drop-shadow(0 0 14px #9fb2ff)"/></g>
  <g transform="translate(1068 376) scale(.8)"><path class="ispk" d="{_STAR}" fill="#b9a7ff" style="animation-delay:3.4s;filter:drop-shadow(0 0 12px #8b6dff)"/></g>
 </svg>
 <div class="itag"><span style="--i:0">Any process.</span><span style="--i:1">One bottleneck.</span><span style="--i:2"><b>The right fix.</b></span></div>
</div></div>
"""


def _h(html, where=st):
    """Draw raw HTML/CSS (st.markdown keeps <style> and <svg>; st.html strips them)."""
    where.markdown(html.replace("\n", " "), unsafe_allow_html=True)


def inject():
    _h(CSS)


def intro():
    """The splash. Pure CSS, fades itself out after ~7s. app.py shows it once per session."""
    _h(INTRO)


def hide_sidebar():
    _h(HIDE_SIDEBAR)


def esc(x):
    return _html.escape(str(x))


def num(value, decimals=0):
    """A number that counts up. 16.5 -> '16' counts up, '.5' stays."""
    whole = int(abs(value))
    sign = "-" if value < 0 else ""
    frac = f"{abs(value):.{decimals}f}".split(".")[1] if decimals else ""
    return f'{sign}<span class="count" style="--to:{whole}"></span>{"." + frac if frac else ""}'


def sidebar_brand():
    _h(f'<div style="margin:6px 0 4px">{LOGO_HTML}</div>'
       f'<div class="sb-tag">Find the bottleneck. Fix what matters.</div>', st.sidebar)


NAV = [("Home", ":material/home:", None), ("Overview", ":material/dashboard:", "Overview"),
       ("Causes", ":material/bar_chart:", "Causes"), ("Operators", ":material/groups:", "Operator × cause"),
         ("Fix simulator", ":material/tune:", "What-if"), ("New problem", ":material/lightbulb:", "New problem"),
       ("Ask AI", ":material/forum:", "Ask AI")]


def sidebar_nav(active, on_click):
    """Icon menu like the mock. on_click(page, tab). The active item gets the glowing pill."""
    for label, icon, tab in NAV:
        key = "nav_" + label.replace(" ", "_")
        st.sidebar.button(label, icon=icon, key=key, on_click=on_click,
                          args=("home",) if tab is None else ("dash", tab))
        if tab == active:
            _h(f"<style>[data-testid='stSidebar'] .st-key-{key} button {{ background: linear-gradient(135deg, #2f5bff, #1c3ad6) !important;"
               f" border: 1px solid rgba(125,149,255,.45) !important; box-shadow: 0 8px 26px rgba(47,91,255,.40) !important; }}"
               f" [data-testid='stSidebar'] .st-key-{key} button p, [data-testid='stSidebar'] .st-key-{key} button [data-testid='stIconMaterial'] {{ color: #fff !important; }}</style>", st.sidebar)


def header(eyebrow, title, grey, sub):
    _h(f'<div class="eyebrow"><div class="dot"></div>{eyebrow}</div>'
       f'<div class="h1">{title} <span>{grey}</span></div><div class="sub">{sub}</div>')


# ---------- cards ----------
def kpi_row(cards):
    """cards: list of dict(label, value, dec, pre, unit, color, note, spark=[numbers])."""
    col = {"green": "#5ff0b4", "amber": "#ffbf5a", "red": "#ff7a8f", "blue": "#9fb2ff"}
    out = []
    for i, c in enumerate(cards):
        sp = ""
        v = c.get("spark")
        if v and len(v) > 3:
            v = [sum(v[max(0, j - 1):j + 2]) / len(v[max(0, j - 1):j + 2]) for j in range(len(v))]
        if v and len(v) > 1:
            lo, hi = min(v), max(v)
            pts = " ".join(f'{"M" if j == 0 else "L"}{84 * j / (len(v) - 1):.1f} {30 - 26 * (x - lo) / ((hi - lo) or 1):.1f}'
                           for j, x in enumerate(v))
            sp = f'<svg class="spark" viewBox="0 0 84 34"><path d="{pts}" stroke="{col[c["color"]]}"/></svg>'
        out.append(f'<div class="glass" style="--d:{i * 0.12}s">{sp}<div class="lbl">{c["label"]}</div>'
                   f'<div class="val">{c.get("pre", "")}{num(c["value"], c.get("dec", 0))}<small>{c.get("unit", "")}</small></div>'
                   f'<div class="pill {c["color"]}"><i></i>{c["note"]}</div></div>')
    _h(f'<div class="grid" style="grid-template-columns:repeat({len(cards)},1fr)">{"".join(out)}</div>')


def gauge(pct, label, note, d=0.2):
    """Ring of 60 ticks: blue = productive, red = lost to stops."""
    n, cx, cy, r1, r2 = 60, 125, 118, 100, 86
    ticks = ""
    for i in range(n):
        a = i / n * 2 * math.pi - math.pi / 2
        col = "#7d95ff" if i / n < pct / 100 else "#ff7a8f"
        ticks += (f'<line x1="{cx + r2 * math.cos(a):.1f}" y1="{cy + r2 * math.sin(a):.1f}" x2="{cx + r1 * math.cos(a):.1f}" '
                  f'y2="{cy + r1 * math.sin(a):.1f}" stroke="{col}" stroke-width="4" stroke-linecap="round" class="tick" '
                  f'style="--d:{0.4 + i * 0.018:.2f}s;filter:drop-shadow(0 0 4px {col}99)"/>')
    f = "font-family=\"Outfit, sans-serif\""
    return (f'<div class="glass" style="--d:{d}s;text-align:center;background:radial-gradient(circle at 50% 0%,rgba(47,86,255,.32),transparent 65%)">'
            f'<div class="lbl" style="text-align:left">{label}</div>'
            f'<svg width="100%" style="max-width:250px" viewBox="0 0 250 236">{ticks}'
            f'<circle cx="{cx}" cy="{cy}" r="74" fill="none" stroke="rgba(255,255,255,.07)"/>'
            f'<text x="{cx}" y="{cy + 8}" text-anchor="middle" fill="#fff" font-size="44" font-weight="300" {f}>{pct:.1f}%</text>'
            f'<text x="{cx}" y="{cy + 30}" text-anchor="middle" fill="#7d95ff" font-size="9" letter-spacing="1.5" {f}>PRODUCTIVE</text></svg>'
            f'<div class="leg"><span><i style="background:#7d95ff"></i>Productive</span><b>{pct:.1f}%</b></div>'
            f'<div class="leg"><span><i style="background:#ff7a8f"></i>Lost to stops</span><b>{100 - pct:.1f}%</b></div>'
            f'<div style="color:#6f78a0;font-size:12px;margin-top:10px">{note}</div></div>')


def ribbon(labels, p25, p50, p90, limit, d=0.4):
    """Cycle time per day: median line on a P25-P90 band, dashed limit, red dots on days over it."""
    n = len(labels)
    W, H, L, R, T, B = 520, 330, 38, 14, 14, 28
    lo = math.floor(min(min(p25), limit) / 10) * 10 - 10
    hi = math.ceil(max(max(p90), limit) / 10) * 10 + 10
    X = (lambda i: L + (W - L - R) * (i / (n - 1 if n > 1 else 1)))
    Y = (lambda v: T + (H - T - B) * (1 - (v - lo) / ((hi - lo) or 1)))
    step = max(10, int(round((hi - lo) / 4 / 10)) * 10)
    g = ""
    for v in range(int(lo // step * step), hi + 1, step):
        if lo <= v <= hi:
            g += (f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="rgba(255,255,255,.06)"/>'
                  f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" fill="#6f78a0" font-size="10.5">{v}</text>')
    top = " ".join(f'{"M" if i == 0 else "L"}{X(i):.1f} {Y(v):.1f}' for i, v in enumerate(p90))
    bot = " ".join(f"L{X(i):.1f} {Y(p25[i]):.1f}" for i in range(n - 1, -1, -1))
    mid = " ".join(f'{"M" if i == 0 else "L"}{X(i):.1f} {Y(v):.1f}' for i, v in enumerate(p50))
    dots = ""
    for i, v in enumerate(p90):
        if v > limit:
            dots += (f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4" fill="#ff7a8f" class="cell" style="--d:{1.4 + i * .04:.2f}s;filter:drop-shadow(0 0 6px #ff4d6a)"/>')
            if v > limit + 12:
                dots += f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4" fill="#ff7a8f" class="pingd"/>'
    idx = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})
    xl = "".join(f'<text x="{X(i):.1f}" y="{H - 6}" text-anchor="{"start" if i == 0 else ("end" if i == n - 1 else "middle")}" fill="#6f78a0" font-size="10.5">{esc(labels[i])}</text>' for i in idx)
    svg = (f'<svg width="100%" viewBox="0 0 {W} {H}" style="margin-top:6px"><defs><linearGradient id="bnd" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" stop-color="#7d95ff" stop-opacity=".5"/><stop offset="1" stop-color="#2a4dff" stop-opacity=".06"/></linearGradient></defs>{g}'
           f'<g class="band"><path d="{top} {bot} Z" fill="url(#bnd)"/></g>'
           f'<line x1="{L}" x2="{W - R}" y1="{Y(limit):.1f}" y2="{Y(limit):.1f}" stroke="#ff7a8f" stroke-dasharray="5 6" stroke-opacity=".8"/>'
           f'<text x="{L + 4}" y="{Y(limit) - 6:.1f}" fill="#ff7a8f" font-size="10.5">Overdue limit {limit} min</text>'
           f'<path class="line" d="{mid}" fill="none" stroke="#cfd8ff" stroke-width="2.4" stroke-linejoin="round" style="filter:drop-shadow(0 0 6px #5574ff)"/>{dots}{xl}</svg>')
    return (f'<div class="glass" style="--d:{d}s"><div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap"><div><div class="lbl">Cycle time per day</div>'
            f'<div style="font-size:13px;color:#8a93bd;margin-top:4px">Median line over the P25–P90 spread</div></div>'
            f'<div style="display:flex;gap:14px;font-size:11.5px;color:#8a93bd;align-items:center;white-space:nowrap">'
            f'<span><i style="display:inline-block;width:14px;height:8px;border-radius:3px;background:rgba(125,149,255,.4);margin-right:6px"></i>P25–P90</span>'
            f'<span><i style="display:inline-block;width:8px;height:8px;border-radius:50%;background:#ff7a8f;margin-right:6px"></i>P90 over limit</span></div></div>{svg}</div>')


def calendar(days, values, green, red, d=0.5):
    """One rounded square per day, coloured by waiting minutes (green / amber / red)."""
    n = len(values)
    cols, rows = 7, math.ceil(n / 7)
    cw, ch, gap = 76, 40, 8
    cells = ""
    for i, (dy, v) in enumerate(zip(days, values)):
        t = min(1, max(0, (v - green) / ((red - green) or 1)))
        col = "#2a8f6d" if v <= green else ("#d6455e" if v >= red else "#c99a3c")
        x, y = (i % cols) * (cw + gap), (i // cols) * (ch + gap)
        cells += (f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="9" fill="{col}" fill-opacity="{0.55 + 0.4 * t:.2f}" class="cell" style="--d:{0.7 + i * .03:.2f}s"/>'
                  f'<text x="{x + 8}" y="{y + 13}" fill="#fff" fill-opacity=".55" font-size="9.5">{esc(dy)}</text>'
                  f'<text x="{x + cw / 2}" y="{y + 31}" text-anchor="middle" fill="#fff" font-size="13">{v:.0f}</text>')
    wd, ht = cols * (cw + gap) - gap, rows * (ch + gap) - gap
    sw = lambda c: f'<i style="width:14px;height:14px;border-radius:4px;background:{c};display:inline-block"></i>'
    return (f'<div class="glass" style="--d:{d}s"><div style="display:flex;justify-content:space-between"><div><div class="lbl">Waiting time · every day</div>'
            f'<div style="font-size:13px;color:#8a93bd;margin-top:4px">Minutes waiting per day. Red is above {red}, green is {green} or less.</div></div>'
            f'<div style="display:flex;gap:6px;align-items:center;font-size:11px;color:#6f78a0">Low {sw("#2a8f6d")}{sw("#c99a3c")}{sw("#d6455e")} High</div></div>'
            f'<svg width="100%" viewBox="0 0 {wd} {ht}" style="margin-top:14px">{cells}</svg></div>')


def bars(title, right, rows, top=3, d=0.3):
    """rows: list of (name, minutes). Top ones glow, rest grey."""
    mx = max(v for _, v in rows) or 1
    body = "".join(
        f'<div class="bar {"" if i < top else "dim"}"><span class="n">{esc(n)}</span>'
        f'<span class="track"><div class="b" style="--w:{100 * v / mx:.0f}%;--d:{d + 0.08 * i:.2f}s"></div></span>'
        f'<span class="m">{v:.0f}</span></div>' for i, (n, v) in enumerate(rows))
    return (f'<div class="glass" style="--d:{d}s"><div class="lbl" style="display:flex;justify-content:space-between">'
            f'<span>{title}</span><span>{right}</span></div>{body}</div>')


def big_result(label, value, dec, note, sub, d=0.4):
    return (f'<div class="glass" style="--d:{d}s;background:radial-gradient(circle at 70% 20%,rgba(53,86,255,.35),'
            f'transparent 60%)"><div class="lbl">{label}</div>'
            f'<div style="font-size:52px;font-weight:300;margin-top:4px">+{num(value, dec)}</div>'
            f'<div class="pill blue"><i></i>{note}</div><div style="color:#8a93bd;font-size:13px;margin-top:12px">{sub}</div></div>')


def row(*blocks, cols="1fr 1fr 1fr"):
    _h(f'<div class="grid" style="grid-template-columns:{cols};margin-top:14px;align-items:stretch">{"".join(blocks)}</div>')


def pareto(rows, d=0.2):
    """rows: list of (cause, minutes, is_operator_error). Bars + running share line + 80% marker."""
    tot = sum(v for _, v, _ in rows) or 1
    W, H, L, R, T, B = 1060, 300, 46, 46, 24, 54
    mx = max(v for _, v, _ in rows) or 1
    top = math.ceil(mx / 500) * 500
    bw = (W - L - R) / len(rows)
    s = ('<defs><linearGradient id="bb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8aa0ff"/><stop offset="1" stop-color="#2a4dff"/></linearGradient>'
         '<linearGradient id="bv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c4b5fd"/><stop offset="1" stop-color="#6d4dff"/></linearGradient></defs>')
    for v in range(0, top + 1, max(100, top // 4)):
        y = T + (H - T - B) * (1 - v / top)
        s += f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" stroke="rgba(255,255,255,.06)"/><text x="{L - 8}" y="{y + 4:.1f}" text-anchor="end" fill="#6f78a0" font-size="11">{v}</text>'
    for p in (0, 50, 80, 100):
        y = T + (H - T - B) * (1 - p / 100)
        s += f'<text x="{W - R + 8}" y="{y + 4:.1f}" fill="#6f78a0" font-size="11">{p}%</text>'
    y80 = T + (H - T - B) * .2
    s += f'<line x1="{L}" x2="{W - R}" y1="{y80:.1f}" y2="{y80:.1f}" stroke="#ffbf5a" stroke-dasharray="5 6" stroke-opacity=".7"/>'
    cum, pts = 0, []
    for i, (n, v, e) in enumerate(rows):
        h = (H - T - B) * v / top
        x, y = L + i * bw + bw * .2, H - B - h
        cum += v
        pts.append((x + bw * .3, T + (H - T - B) * (1 - cum / tot)))
        glow = "rgba(109,77,255,.5)" if e else "rgba(63,99,255,.5)"
        s += (f'<rect class="cell" style="--d:{.3 + i * .08:.2f}s;transform-origin:bottom;filter:drop-shadow(0 0 8px {glow})" x="{x:.1f}" y="{y:.1f}" width="{bw * .6:.1f}" height="{h:.1f}" rx="8" '
              f'fill="url(#{"bv" if e else "bb"})"/>'
              f'<text x="{x + bw * .3:.1f}" y="{y - 8:.1f}" text-anchor="middle" fill="#fff" font-size="12">{v:.0f}</text>'
              f'<text x="{x + bw * .3:.1f}" y="{H - B + 20}" text-anchor="middle" fill="#8a93bd" font-size="11.5">{esc(n)}</text>')
    s += (f'<path class="line" d="{" ".join(("M" if i == 0 else "L") + f"{px:.1f} {py:.1f}" for i, (px, py) in enumerate(pts))}" fill="none" stroke="#ffbf5a" stroke-width="2.4" style="filter:drop-shadow(0 0 6px #ffbf5a)"/>'
          + "".join(f'<circle class="cell" style="--d:{1.2 + i * .08:.2f}s" cx="{px:.1f}" cy="{py:.1f}" r="4" fill="#ffbf5a"/>' for i, (px, py) in enumerate(pts))
          + f'<text x="{W - R - 4}" y="{y80 - 6:.1f}" text-anchor="end" fill="#ffbf5a" font-size="11">80% of all lost time</text>')
    return (f'<div class="glass" style="--d:{d}s"><div style="display:flex;justify-content:space-between;align-items:flex-start"><div><div class="lbl">Pareto of causes</div>'
            f'<div style="font-size:13px;color:#8a93bd;margin-top:4px">Minutes lost per cause, with the running share on top</div></div>'
            f'<div style="display:flex;gap:16px;font-size:12px;color:#8a93bd"><span><i style="display:inline-block;width:10px;height:10px;border-radius:3px;background:#5b7cff;margin-right:6px"></i>Other causes</span>'
            f'<span><i style="display:inline-block;width:10px;height:10px;border-radius:3px;background:#8b6dff;margin-right:6px"></i>Operator error</span></div></div>'
            f'<svg width="100%" viewBox="0 0 {W} {H}">{s}</svg></div>')


def op_cards(ops):
    """ops: list of dict(name, batches, per, vs). vs = % above (+) or below (-) the team, per batch."""
    out = []
    for i, o in enumerate(ops):
        c = "red" if o["vs"] > 10 else ("green" if o["vs"] < -10 else "amber")
        out.append(f'<div class="glass" style="--d:{i * .1:.1f}s"><div class="opc"><div class="av">{esc(o["name"][:1].upper())}</div>'
                   f'<div><div style="font-size:16px">{esc(o["name"])}</div><div style="font-size:12px;color:#6f78a0">{o["batches"]} batches</div></div></div>'
                   f'<div class="val" style="font-size:28px;margin-top:14px">{o["per"]:.1f}<small>min lost / batch</small></div>'
                   f'<div class="pill {c}"><i></i>{o["vs"]:+.0f}% vs team</div></div>')
    _h(f'<div class="grid" style="grid-template-columns:repeat({max(1, min(len(ops), 5))},1fr)">{"".join(out)}</div>')


def callout(text):
    _h(f'<div class="call"><span style="font-size:18px">✦</span><span>{text}</span></div>')


def heat(ops, causes, cells, diverging, fmt, scale):
    """cells[r][c] = number or None. diverging: red above 0, green below 0. scale = value that is full colour."""
    def color(v):
        if v is None:
            return "rgba(255,255,255,.04)"
        t = min(1, abs(v) / (scale or 1))
        if diverging:
            return f"rgba(255,77,106,{.15 + t * .75:.2f})" if v >= 0 else f"rgba(46,200,150,{.15 + t * .7:.2f})"
        return f"rgba(60,100,255,{.12 + t * .8:.2f})"
    head = "".join(f"<th>{esc(c)}</th>" for c in causes)
    body = ""
    for r, o in enumerate(ops):
        body += f"<tr><td>{esc(o)}</td>" + "".join(
            f'<td><div class="c" style="--d:{.2 + (r * len(causes) + k) * .02:.2f}s;background:{color(v)}">{"–" if v is None else fmt(v)}</div></td>'
            for k, v in enumerate(cells[r])) + "</tr>"
    return f'<table class="heat"><tr><th></th>{head}</tr>{body}</table>'


# ---------- home page ----------
_ICONS = {"find": "◎", "rank": "▤", "sim": "⇄", "cost": "₹"}


def home_nav():
    _h(f'<div style="display:flex;align-items:center;justify-content:space-between;padding:4px 0 10px">{LOGO_HTML.replace("max-width:220px", "max-width:170px")}'
       f'<div style="display:flex;gap:30px;color:#8a93bd;font-size:14px"><span>How it works</span><span>Your data</span><span>What you get</span></div></div>')


def home_hero_text():
    _h('<div class="eyebrow"><div class="dot"></div>Process bottleneck diagnosis</div>'
       '<div class="hero-h1">See where work gets stuck. <span>Fix the right thing first.</span></div>'
       '<div class="lead">Give Opsight the timestamps from any repeatable process: orders, tickets, batches, requests. '
       'It finds the step that limits throughput, explains why, and ranks the fixes by what they are worth.</div>')


def home_hero_note():
    _h('<div style="margin-top:6px;color:#6f78a0;font-size:13px">Works for factories, kitchens, help desks, hospitals, warehouses and campus services.</div>')


def home_illustration():
    belt = "".join(f'<i class="w" style="--t:6s;--s:{i * .55}s"></i>' for i in range(5)) + "".join(f'<i style="--t:3s;--s:{i * .6}s"></i>' for i in range(4))
    _h('<div class="glass" style="padding:26px 28px 22px"><div class="lbl" style="display:flex;justify-content:space-between"><span>How Opsight sees a process</span><span>Illustration</span></div>'
       f'<div class="pipe"><div class="belt">{belt}</div>'
       '<div class="node"><b>1</b>Intake</div><div class="node"><b>2</b>Prepare</div>'
       '<div class="node hot"><em>Bottleneck</em><b>3</b>Process</div><div class="node"><b>4</b>Release</div></div>'
       '<div style="display:flex;gap:10px;margin-top:6px;flex-wrap:wrap"><span class="pill amber"><i></i>Queue builds before step 3</span>'
       '<span class="pill red"><i></i>Slowest step limits the whole line</span><span class="pill green"><i></i>Fix it, everything speeds up</span></div></div>')


def home_sections():
    steps = [("01", "Load your process data", "One row per step of each case, with start and end times. Filter by product, team, shift or period."),
             ("02", "Find the bottleneck", "Waiting, processing and cycle time per step, plus the causes behind the delay, ranked by minutes lost."),
             ("03", "Test a fix before you try it", "Cut a cause by a chosen percentage and see the throughput gain, the new bottleneck and the cost saved.")]
    s = "".join(f'<div class="glass step" style="--d:{.1 * i}s"><div class="n">{a}</div><h3>{b}</h3><p>{c}</p></div>' for i, (a, b, c) in enumerate(steps, 1))
    _h(f'<div class="eyebrow" style="margin-top:34px">How it works</div><div style="font-size:28px;font-weight:300;margin:6px 0 18px">From raw timestamps to a decision</div>'
       f'<div class="grid" style="grid-template-columns:repeat(3,1fr)">{s}</div>')
    rows = [("case_id", "Unit of work (batch, order, ticket)"), ("step", "Name of the process step"), ("start, end", "When the step began and finished"),
            ("cause", "Optional: reason for a delay"), ("role", "Optional: who or what did the work")]
    t = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows)
    feats = [("find", "Bottleneck finder", "Pinpoints the step that caps throughput."), ("rank", "Cause ranking", "Pareto of delays and who they link to."),
             ("sim", "Fix simulator", "Tests cuts and shows the new bottleneck."), ("cost", "Cost of delay", "Turns lost minutes into money.")]
    f = "".join(f'<div class="glass feat"><div class="i">{_ICONS[k]}</div><h4>{a}</h4><p>{b}</p></div>' for k, a, b in feats)
    _h(f'<div class="grid" style="grid-template-columns:1fr 1.25fr;margin-top:16px"><div class="glass"><div class="lbl">What your data needs</div>'
       f'<table class="t"><tr><th>Column</th><th>Meaning</th></tr>{t}</table></div>'
       f'<div class="grid" style="grid-template-columns:1fr 1fr">{f}</div></div>')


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
