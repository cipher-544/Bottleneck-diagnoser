"""fishbone_chart.py - live fishbone (cause-and-effect) diagram for the Causes page.

Head = the problem (downtime minutes in view). Each big bone = a process step (from the cause -> step map).
Each small bone = a cause with its minutes and how many cases it hit. Redraws with filters and uploads.
Only real numbers from the data in view; nothing is estimated here.
"""
import plotly.graph_objects as go

MAX_BONES, MAX_CAUSES = 6, 4
BLUE, RED, GREY, TEXT = "#5b7cff", "#ff6b8a", "#3a4470", "#c9d0f2"


def fishbone(c, step_map, n_cases):
    """c: cause minutes table (one row per case, one column per cause). step_map: cause -> step."""
    tot = c.sum()
    tot = tot[tot > 0]
    hits = (c[tot.index] > 0).sum()
    groups = {}
    for cause, m in tot.items():
        groups.setdefault(step_map.get(cause, cause), []).append((cause, float(m), int(hits[cause])))
    order = sorted(groups, key=lambda s: -sum(m for _, m, _ in groups[s]))
    if len(order) > MAX_BONES:                                   # keep the chart readable: extra steps -> "Other"
        rest = [x for s in order[MAX_BONES - 1:] for x in groups[s]]
        order = order[:MAX_BONES - 1] + ["Other steps"]
        groups["Other steps"] = rest
    worst = order[0] if order else None

    fig = go.Figure()
    line = lambda x0, y0, x1, y1, col, w: fig.add_shape(type="line", x0=x0, y0=y0, x1=x1, y1=y1, line=dict(color=col, width=w))
    note = lambda x, y, t, **kw: fig.add_annotation(x=x, y=y, text=t, showarrow=False, **kw)

    k = len(order)
    cols = (k + 1) // 2                                          # bones per side
    gap = 11.0
    x_head = cols * gap + 1
    line(0, 0, x_head, 0, BLUE, 4)                               # spine
    total = float(tot.sum())
    note(x_head + 0.3, 0, f"<b>Downtime</b><br>{total:,.0f} min<br>n = {n_cases}", xanchor="left",
         font=dict(size=13, color="#fff"), bgcolor="#1c3ad6", bordercolor="#7d95ff", borderpad=8)

    for i, step in enumerate(order):                             # biggest step nearest the head
        up = 1 if i % 2 == 0 else -1
        xr = x_head - 1 - (i // 2) * gap                         # where the bone meets the spine
        xl, yl = xr - 3.2, up * 6.0                              # outer end of the bone
        col = RED if step == worst else BLUE
        line(xl, yl, xr, 0, col, 3)
        mins = sum(m for _, m, _ in groups[step])
        note(xl, yl + up * 0.9, f"<b>{step}</b> · {mins:,.0f} min" + ("  (bottleneck)" if step == worst else ""),
             xanchor="center", font=dict(size=12, color=col))
        items = sorted(groups[step], key=lambda x: -x[1])
        shown, extra = items[:MAX_CAUSES], items[MAX_CAUSES:]
        if extra:
            shown = shown + [(f"+{len(extra)} more", sum(m for _, m, _ in extra), max(h for *_, h in extra))]
        for j, (cause, m, h) in enumerate(shown):                # small bones along the big bone
            t = (j + 1) / (len(shown) + 1)
            px, py = xr + (xl - xr) * t, yl * t
            line(px - 2.2, py, px, py, GREY, 1.5)
            note(px - 2.3, py, f"{cause} · {m:,.0f} min ({h} of {n_cases})", xanchor="right",
                 font=dict(size=10.5, color=TEXT))

    fig.update_xaxes(visible=False, range=[-9, x_head + 4.5])
    fig.update_yaxes(visible=False, range=[-8, 8])
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=470,
                      margin=dict(l=10, r=10, t=10, b=10), font=dict(family="Outfit", color=TEXT), showlegend=False)
    return fig
