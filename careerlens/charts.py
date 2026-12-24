"""Plotly charts in the Hirevia V2 status palette."""
import plotly.graph_objects as go
from careerlens.metrics import compute_coverage
from careerlens.models import Analysis

# Keep in sync with the --hv-*-line tokens in v2_styles.py
MATCHED = "#2fa37c"
UNCERTAIN = "#c98d1f"
MISSING = "#6d8bd0"
SURFACE = "#1c181a"
TEXT = "#F4EBDD"

# No toolbar or drag zoom: both get in the way of scrolling on phones
CONFIG = {"displayModeBar": False, "scrollZoom": False}


def _layout(fig, height, **extra):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT),
        margin=dict(l=4, r=4, t=8, b=8),
        height=height,
        dragmode=False,
        **extra,
    )
    return fig


def donut(a: Analysis):
    """Coverage ring. The status tiles beside it act as its legend."""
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
        labels=labels, values=values, hole=0.8, sort=False, direction="clockwise",
        marker=dict(colors=colors, line=dict(color=SURFACE, width=3)),
        textinfo="none", hovertemplate="%{label}: %{value}<extra></extra>",
    ))
    fig.add_annotation(text=f"<b>{m['coverage']}%</b>", showarrow=False, y=0.54, font=dict(size=54, color=TEXT))
    fig.add_annotation(text="coverage", showarrow=False, y=0.33, font=dict(size=14, color="#c5b8b1"))
    return _layout(fig, 270, showlegend=False)


def category_bars(a: Analysis):
    m = compute_coverage(a)
    names = sorted({name for name, status in m["categories"].keys()})
    if not names:
        names = ["No requirements"]
    fig = go.Figure()
    for status, color in [("Matched", MATCHED), ("Uncertain", UNCERTAIN), ("Not demonstrated", MISSING)]:
        vals = [m["categories"].get((name, status), 0) for name in names]
        fig.add_bar(
            name=status, x=vals, y=names, orientation="h",
            marker=dict(color=color, line=dict(color=SURFACE, width=2)),
            text=[v or "" for v in vals], textposition="inside", insidetextanchor="middle", textangle=0,
            textfont=dict(color="#111014", size=13),
            hovertemplate="%{y}<br>" + status + ": %{x}<extra></extra>",
        )
    return _layout(
        fig, 90 + 40 * len(names), barmode="stack", bargap=0.4,
        xaxis=dict(visible=False, fixedrange=True),
        yaxis=dict(autorange="reversed", fixedrange=True, automargin=True, ticksuffix="  "),
        legend=dict(orientation="h", y=0, yanchor="top", x=0, traceorder="normal", itemclick=False, itemdoubleclick=False),
    )
