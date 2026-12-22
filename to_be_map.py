"""
DAY 5: To-be process map (swimlanes) = the line AFTER Phase 1 fixes (Hypothesis)
Run from the repo root:  python to_be_map.py
Writes docs/to_be_map.drawio (open in draw.io to edit) and outputs/to_be_map.png
Phase 1 = operator training + inventory reorder (docs/proposal.md), LIKELY case.
Cut % are read from FIXES in scenarios.py (A14 v2), so the map can never drift from it.
Every "was" number comes from combined.py (38 observed + 198 synthetic).
Purple boxes = NEW controls and roles (Assumed). Phase 2 (PM) is shown but NOT counted.
"""
from pathlib import Path
from xml.sax.saxutils import escape
import re, textwrap, ast
import pandas as pd
from combined import load, split_label, CAUSE_STEP

ROOT = Path(__file__).parent
batches, causes, _ = load()
n = len(batches)
n_obs = int((batches["Data type"] == "observed").sum())
n_syn = n - n_obs

# read FIXES from scenarios.py without running it (same cut % as Day 4)
tree = ast.parse((ROOT / "scenarios.py").read_text(encoding="utf-8"))
FIXES = next(ast.literal_eval(s.value) for s in tree.body
             if isinstance(s, ast.Assign) and getattr(s.targets[0], "id", "") == "FIXES")
LIKELY = 1                                     # (best, likely, worst) -> index 1
PHASE1 = ["Operator training", "Inventory reorder"]

after = causes.copy()
for fix in PHASE1:
    cols, cuts = FIXES[fix]
    after[cols] = after[cols] * (1 - cuts[LIKELY])          # multiplies on what's left
pm_cols, pm_cuts = FIXES["Preventive maintenance"]

was, now = causes.sum(), after.sum()
step_was = was.groupby(was.index.map(CAUSE_STEP)).sum()
step_now = now.groupby(now.index.map(CAUSE_STEP)).sum()
ideal = batches["Min batch time"].to_numpy()
cyc_was = batches["Cycle min"]
cyc_now = pd.Series(ideal + after.sum(axis=1).to_numpy())
W = lambda c: f"{was[c]:.0f}"
L = lambda c: f"{now[c]:.0f}"
rew = ["Batch coding error", "Labeling error", "Label switch"]
fail_p2 = now["Machine failure"] * (1 - pm_cuts[LIKELY])

# checks: fixes never add time, and the jam stays at filling and capping
assert (now <= was).all(), "a fix added downtime"
assert step_now.idxmax() == "Filling and capping", "bottleneck moved: redraw the map"

def e(s): return escape(s,{'"':'&quot;'})
R,RS,Y,YS,B,BS,G,GS,P,PS="#f8cecc","#b85450","#fff2cc","#d6b656","#dae8fc","#6c8ebf","#d5e8d4","#82b366","#e1d5e7","#9673a6"
lanes=[("Supervisor",40),("Store / purchase (PPC)",190),("Operator",340),("Maintenance",490),("Packing crew",640)]
# id: x,y,w,h,text,fill,stroke,kind
N={
"order":(60,75,170,70,"<b>Order released</b><br>every 75 min (600 ml), 110 min (2 L), A9",B,BS,"box"),
"queue":(300,75,160,70,"<b>Queue</b><br>same as as-is (synthetic)",B,BS,"box"),
"train":(520,55,250,110,"<b>NEW (Phase 1): in-house training</b><br>settings card (SOP) at filler<br>trainer: senior operator",P,PS,"box"),
"kpi":(1130,48,330,125,"<b>NEW: daily KPI board</b><br>backlog, median cycle, overdue, rework<br>amber: supervisor, same shift<br>red: manager, 24 h",P,PS,"box"),
"dstock":(315,205,130,110,"Materials in stock?",Y,YS,"dia"),
"wait":(60,205,190,110,f"<b>Wait for materials</b><br>Inventory shortage was {W('Inventory shortage')}, likely {L('Inventory shortage')} min<br>target under 25 of {n} hits",Y,YS,"box"),
"reorder":(480,205,210,100,"<b>NEW (Phase 1): ABC reorder levels</b><br>daily stock check by PPC + purchase",P,PS,"box"),
"mix":(500,360,160,100,f"<b>1. Syrup mixing</b><br>Batch change was {W('Batch change')}, likely {L('Batch change')} min",G,GS,"box"),
"fill":(720,355,190,110,f"<b>2. Filling and capping</b><br>still the BOTTLENECK<br>was {step_was['Filling and capping']:.0f}, likely {step_now['Filling and capping']:.0f} min",R,RS,"box"),
"dmach":(740,505,130,110,"Machine running?",Y,YS,"dia"),
"pm":(480,510,210,90,f"<b>PHASE 2: PM checklist</b><br>not counted here; likely failure {fail_p2:.0f} min",P,PS,"box"),
"fix":(950,515,190,90,f"<b>Repair</b><br>Machine failure {W('Machine failure')} min (no change in Phase 1)",R,RS,"box"),
"lab":(950,360,170,100,"<b>3. Labeling and coding</b>",G,GS,"box"),
"dlab":(1170,355,130,110,"Code and label OK?",Y,YS,"dia"),
"rework":(1360,355,220,110,f"<b>Rework</b><br>was {was[rew].sum():.0f}, likely {now[rew].sum():.0f} min<br>target 108 or fewer of {n} batches",Y,YS,"box"),
"pack":(1150,665,170,80,f"<b>4. Packing</b><br>Other {W('Other')}, conveyor jam {W('Conveyor belt jam')} min (no change)",G,GS,"box"),
"done":(1400,660,190,90,f"<b>Done</b><br>median cycle {cyc_was.median():.0f} to {cyc_now.median():.0f} min<br>P90 {cyc_was.quantile(.9):.0f} to {cyc_now.quantile(.9):.1f} min",B,BS,"box"),
}
E=[("order","queue","",0,[]),
("queue","dstock","",0,[]),
("dstock","wait","No",0,[]),
("wait","dstock","retry when stock arrives",1,[(155,330),(345,330)]),
("dstock","mix","Yes: hand-off store to operator",0,[(380,410)]),
("mix","fill","",0,[]),
("fill","dmach","",0,[]),
("dmach","fix","No",0,[]),
("fix","fill","fixed",1,[(1045,480),(870,480)]),
("fill","lab","",0,[]),
("lab","dlab","",0,[]),
("dlab","rework","No",0,[]),
("rework","lab","rework loop",1,[(1470,335),(1035,335)]),
("dlab","pack","Yes: hand-off to packing",0,[]),
("pack","done","",0,[]),
("train","fill","Phase 1",1,[]),
("reorder","dstock","",1,[]),
("pm","dmach","Phase 2",1,[]),
("done","kpi","",1,[(1610,705),(1610,110)]),
]
TITLE=f"To-be (Hypothesis): after Phase 1 fixes, likely case (n = {n}: {n_obs} observed + {n_syn} synthetic)"
FOOT=(f"Phase 1 = operator training + inventory reorder; minutes = as-is x likely cut (A14 v2, read from scenarios.py). Downtime {was.sum():.0f} to {now.sum():.0f} min. Done -> KPI board = daily numbers. "
      "Purple = new control or role (Assumed). Phase 2 PM shown, not counted. KPI levels A15. Cause-to-step A8, order release A9. "
      "Hypothesis until the 2-week pilot meets the kpi_plan.md targets. Dashed = loop back or control.")

# ---- drawio ----
cells=[]
for i,(n,y) in enumerate(lanes):
    cells.append(f'<mxCell id="lane{i}" value="{e("<b>"+n+"</b>")}" style="rounded=0;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#cccccc;align=left;verticalAlign=top;spacingLeft=8;fontSize=12;" vertex="1" parent="1"><mxGeometry x="20" y="{y}" width="1600" height="140" as="geometry"/></mxCell>')
for k,(x,y,w,h,t,f,s,kind) in N.items():
    shape="rhombus;" if kind=="dia" else "rounded=1;"
    bold="strokeWidth=3;" if k=="fill" else ""
    cells.append(f'<mxCell id="{k}" value="{e(t)}" style="{shape}whiteSpace=wrap;html=1;fillColor={f};strokeColor={s};fontSize=11;{bold}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
for i,(a,b,l,d,pts) in enumerate(E):
    p='<Array as="points">'+"".join(f'<mxPoint x="{px}" y="{py}"/>' for px,py in pts)+'</Array>' if pts else ""
    st="dashed=1;" if d else ""
    cells.append(f'<mxCell id="e{i}" value="{e(l)}" style="endArrow=block;html=1;strokeWidth=2;fontSize=10;{st}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry">{p}</mxGeometry></mxCell>')
cells.append(f'<mxCell id="t" value="{e("<b>"+TITLE+"</b>")}" style="text;html=1;fontSize=16;align=left;" vertex="1" parent="1"><mxGeometry x="20" y="5" width="1200" height="30" as="geometry"/></mxCell>')
cells.append(f'<mxCell id="f" value="{e(FOOT)}" style="text;html=1;whiteSpace=wrap;fontSize=11;align=left;fontColor=#555555;" vertex="1" parent="1"><mxGeometry x="20" y="790" width="1600" height="40" as="geometry"/></mxCell>')
x=f'<mxfile host="app.diagrams.net"><diagram name="To-be map" id="tobe"><mxGraphModel dx="1700" dy="900" grid="1" gridSize="10" page="1" pageWidth="1700" pageHeight="850"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'
import xml.etree.ElementTree as ET; ET.fromstring(x)   # fails loudly if the XML is broken
(ROOT / "docs" / "to_be_map.drawio").write_text(x, encoding="utf-8")

# ---- png ----
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
fig,ax=plt.subplots(figsize=(20,10.6)); ax.set_xlim(0,1640); ax.set_ylim(850,0); ax.axis("off")
def plain(t): return re.sub(r"<[^>]+>","",t.replace("<br>","\n"))
for n,y in lanes:
    ax.add_patch(Rectangle((20,y),1600,140,fc="#f5f5f5",ec="#cccccc")); ax.text(28,y+14,n,fontsize=11,weight="bold",va="center")
def center(k): x,y,w,h=N[k][:4]; return x+w/2,y+h/2
for k,(x,y,w,h,t,f,s,kind) in N.items():
    if kind=="dia":
        ax.add_patch(Polygon([(x+w/2,y),(x+w,y+h/2),(x+w/2,y+h),(x,y+h/2)],fc=f,ec=s,lw=1.5))
    else:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=8",fc=f,ec=s,lw=3 if k=="fill" else 1.5))
    lines=[]
    for i,seg in enumerate(t.split("<br>")):
        lines+= textwrap.wrap(re.sub(r"<[^>]+>","",seg), 24 if kind=="box" else 13) or [""]
    txt="\n".join(lines)
    ax.text(x+w/2,y+h/2,txt,ha="center",va="center",fontsize=8.5,weight="bold" if kind=="dia" else "normal")
def border(k,tx,ty):
    x,y,w,h=N[k][:4]; cx,cy=x+w/2,y+h/2; dx,dy=tx-cx,ty-cy
    if dx==0 and dy==0: return cx,cy
    if N[k][7]=="dia":
        s=1/(abs(dx)/(w/2)+abs(dy)/(h/2))
    else:
        s=min((w/2)/abs(dx) if dx else 1e9,(h/2)/abs(dy) if dy else 1e9)
    return cx+dx*s,cy+dy*s
for a,b,l,d,pts in E:
    ca,cb=center(a),center(b)
    path=[ca]+pts+[cb]
    p0=border(a,*path[1]); p1=border(b,*path[-2])
    path=[p0]+pts+[p1]
    ls="--" if d else "-"
    for (x1,y1),(x2,y2) in zip(path[:-2],path[1:-1]): ax.plot([x1,x2],[y1,y2],ls=ls,c="black",lw=1.6)
    ax.annotate("",xy=path[-1],xytext=path[-2],arrowprops=dict(arrowstyle="-|>",lw=1.6,color="black",ls=ls))
    if l:
        mx,my=[(path[i][0]+path[i+1][0])/2 for i in [len(path)//2-1]][0],[(path[i][1]+path[i+1][1])/2 for i in [len(path)//2-1]][0]
        ax.text(mx,my-8,l,fontsize=8,ha="center",color="#333333",bbox=dict(fc="white",ec="none",pad=1))
ax.text(20,20,TITLE,fontsize=15,weight="bold",va="center")
ax.text(20,812,"\n".join(textwrap.wrap(FOOT,190)),fontsize=9,color="#555555",va="center")
plt.savefig(ROOT / "outputs" / "to_be_map.png", dpi=110, bbox_inches="tight")
print(f"Saved docs/to_be_map.drawio and outputs/to_be_map.png ({split_label(batches)}, downtime {was.sum():.0f} -> {now.sum():.0f} min, likely)")
