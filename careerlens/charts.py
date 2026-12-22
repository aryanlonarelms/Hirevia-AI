"""Plotly charts in the screenshot's blue / slate palette."""
import plotly.graph_objects as go
from careerlens.metrics import compute_coverage
from careerlens.models import Analysis

MATCHED = "#2768F6"
UNCERTAIN = "#7991C4"
MISSING = "#687080"


def _layout(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#F4EBDD"),
        margin=dict(l=12, r=12, t=18, b=20),
        legend=dict(orientation="h", y=-0.18, x=0.0),
        height=330,
    )
    return fig


def donut(a: Analysis):
    m = compute_coverage(a)
    values = [m["matched"], m["uncertain"], m["missing"]]
    if not sum(values):
        values = [1]
        labels = ["No requirements"]
        colors = ["#505050"]
    else:
        labels = ["Matched", "Uncertain", "Not demonstrated"]
        colors = [MATCHED, UNCERTAIN, MISSING]
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.74, sort=False,
        marker=dict(colors=colors), textinfo="none", hovertemplate="%{label}: %{value}<extra></extra>",
    ))
    fig.add_annotation(text=f"<b>{m['coverage']}%</b><br><span style='font-size:11px'>coverage</span>",
                       showarrow=False, font=dict(size=27, color="#F4EBDD"))
    return _layout(fig)


def category_bars(a: Analysis):
    m = compute_coverage(a)
    names = sorted({name for name, status in m["categories"].keys()})
    if not names:
        names = ["No requirements"]
    fig = go.Figure()
    for status, color in [("Matched", MATCHED), ("Uncertain", UNCERTAIN), ("Not demonstrated", MISSING)]:
        vals = [m["categories"].get((name, status), 0) for name in names]
        fig.add_bar(name=status, x=vals, y=names, orientation="h", marker_color=color)
    fig.update_layout(barmode="stack", xaxis=dict(dtick=1, gridcolor="#363039"),
                      yaxis=dict(autorange="reversed"))
    return _layout(fig)
