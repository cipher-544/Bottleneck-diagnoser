"""
DAY 3: As-is process map (swimlanes), built FROM THE DATA
Run from the repo root:  python as_is_map.py   (after metrics.py, pareto.py)
Writes docs/as_is_map.drawio (open in draw.io to edit) and outputs/as_is_map.png
Every number on the map is read from combined.py (38 observed + 198 synthetic),
so the map can never drift from the data. Layout = box positions below (x, y, w, h).
"""
from pathlib import Path
from xml.sax.saxutils import escape
import re, textwrap
import pandas as pd
from combined import load, split_label, CAUSE_STEP

ROOT = Path(__file__).parent
batches, causes, _ = load()
syn = pd.read_csv(ROOT / "synthetic" / "batches_synthetic.csv")
n = len(batches)
n_obs = int((batches["Data type"] == "observed").sum())
n_syn = n - n_obs
mins = causes.sum()                      # minutes per cause
hits = (causes > 0).sum()                # batches hit per cause
step_min = mins.groupby(mins.index.map(CAUSE_STEP)).sum()
total = mins.sum()
obs_total = batches.loc[batches["Data type"] == "observed", "Downtime min"].sum()
queue_med = syn["Queue wait min"].median()           # queue only exists in synthetic
cycle_med = batches["Cycle min"].median()
rework = int(batches["Had rework"].sum())
M = lambda c: f"{mins.get(c, 0):.0f}"

def e(s): return escape(s,{'"':'&quot;'})
R,RS,Y,YS,B,BS,G,GS="#f8cecc","#b85450","#fff2cc","#d6b656","#dae8fc","#6c8ebf","#d5e8d4","#82b366"
lanes=[("Supervisor",40),("Store / purchase",190),("Operator",340),("Maintenance",490),("Packing crew",640)]
# id: x,y,w,h,text,fill,stroke,kind
N={
"order":(60,75,170,70,"<b>Order released</b><br>every 75 min (600 ml), 110 min (2 L), A9",B,BS,"box"),
"queue":(300,75,160,70,f"<b>Queue</b><br>wait median {queue_med:.0f} min (synthetic)",B,BS,"box"),
"dstock":(315,205,130,110,"Materials in stock?",Y,YS,"dia"),
"wait":(70,220,170,80,f"<b>Wait for materials</b><br>Inventory shortage {M('Inventory shortage')} min, {hits['Inventory shortage']} hits",R,RS,"box"),
"mix":(500,365,160,90,f"<b>1. Syrup mixing</b><br>Batch change {M('Batch change')} min",G,GS,"box"),
"fill":(720,365,170,90,f"<b>2. Filling and capping</b><br>BOTTLENECK {step_min['Filling and capping']:.0f} min<br>adjustment {M('Machine adjustment')}, spill {M('Product spill')}, calibration {M('Calibration error')}",R,RS,"box"),
"dmach":(740,505,130,110,"Machine running?",Y,YS,"dia"),
"fix":(950,520,180,80,f"<b>Repair (hand-off to maintenance)</b><br>Machine failure {M('Machine failure')} min, {hits['Machine failure']} hits",R,RS,"box"),
"lab":(950,365,170,90,"<b>3. Labeling and coding</b>",G,GS,"box"),
"dlab":(1170,355,130,110,"Code and label OK?",Y,YS,"dia"),
"rework":(1370,365,200,90,f"<b>Rework</b><br>coding error {M('Batch coding error')}, label error {M('Labeling error')}, label switch {M('Label switch')} min",R,RS,"box"),
"pack":(1150,665,170,80,f"<b>4. Packing</b><br>Other {M('Other')}, conveyor jam {M('Conveyor belt jam')} min",G,GS,"box"),
"done":(1420,665,170,80,f"<b>Done</b><br>cycle median {cycle_med:.0f} min vs 60 min minimum",B,BS,"box"),
}
# edges: src, dst, label, dashed, waypoints, exit side(s) for drawio
E=[("order","queue","",0,[]),
("queue","dstock","",0,[]),
("dstock","wait","No",0,[]),
("wait","dstock","retry when stock arrives",1,[(155,330),(345,330)]),
("dstock","mix","Yes: hand-off store to operator",0,[(380,410)]),
("mix","fill","",0,[]),
("fill","dmach","",0,[]),
("dmach","fix","No",0,[]),
("fix","fill","fixed",1,[(1040,480),(860,480)]),
("fill","lab","",0,[]),
("lab","dlab","",0,[]),
("dlab","rework","No",0,[]),
("rework","lab","rework loop",1,[(1470,335),(1035,335)]),
("dlab","pack","Yes: hand-off to packing",0,[]),
("pack","done","",0,[]),
]
TITLE=f"As-is: soda line, Aug 29 to Sep 28 2024 (n = {n}: {n_obs} observed + {n_syn} synthetic)"
FOOT=(f"Downtime minutes: {total:.0f} min over {n} batches ({obs_total:.0f} observed from {n_obs} real + {total-obs_total:.0f} synthetic copied from real). Queue wait and order release SYNTHETIC/ASSUMED (A9). Cause-to-step ASSUMED (A8). "
      f"Roles and hand-offs ASSUMED (data names only operators). Red = time lost. Dashed = loop back. Rework: {rework} of {n} batches had operator-error minutes.")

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
x=f'<mxfile host="app.diagrams.net"><diagram name="As-is map" id="asis"><mxGraphModel dx="1700" dy="900" grid="1" gridSize="10" page="1" pageWidth="1700" pageHeight="850"><root><mxCell id="0"/><mxCell id="1" parent="0"/>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'
import xml.etree.ElementTree as ET; ET.fromstring(x)   # fails loudly if the XML is broken
(ROOT / "docs" / "as_is_map.drawio").write_text(x, encoding="utf-8")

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
    first=len(textwrap.wrap(re.sub(r"<[^>]+>","",t.split("<br>")[0]),24))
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
plt.savefig(ROOT / "outputs" / "as_is_map.png", dpi=110, bbox_inches="tight")
print(f"Saved docs/as_is_map.drawio and outputs/as_is_map.png ({split_label(batches)}, downtime {total:.0f} min)")
