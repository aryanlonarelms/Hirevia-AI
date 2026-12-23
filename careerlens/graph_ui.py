"""Interactive Evidence Graph section of Proof Lab. Repository text is escaped.

Like claim verification, it is rebuilt from the evidence on screen on every run and never stored.
"""
from hashlib import sha1
from html import escape

import plotly.graph_objects as go
import streamlit as st

from careerlens import charts, session
from careerlens.claim_models import ResumeSkills
from careerlens.evidence_models import Category, SourceAnalysis
from careerlens.evidence_ui import STYLE, finding_rows
from careerlens.graph_data import NAMED, NOT_NAMED, RULED_OUT, EvidenceGraph, build_graph, positions, short_labels
from careerlens.proof_models import RepoReport
from careerlens.repo_analyzer import clean

MAX_LINK_FINDINGS = 10
ROW_PIXELS = 46
INK = charts.TEXT
FILE_COLOR, IDLE_COLOR = "#c5b8b1", "#6f6664"
OVERVIEW = "All technologies (overview)"
FILTERS = {"All evidence": None, "Implementation": Category.IMPLEMENTATION, "Import only": Category.IMPORT_ONLY}
COLOR = {Category.IMPLEMENTATION: charts.MATCHED, Category.IMPORT_ONLY: charts.UNCERTAIN}
DASH = {Category.IMPLEMENTATION: "solid", Category.IMPORT_ONLY: "dash"}  # so colour is not the only signal
RESUME_NOTE = {NAMED: "Named in your resume", NOT_NAMED: "Not named in your resume",
               RULED_OUT: "Your resume mentions it, but not as a skill you claim"}


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def _wrapped(path: str, width: int = 34) -> str:
    """Full path for hover text, broken into lines that fit a phone."""
    text = clean(path, 300)
    return "<br>".join(escape(text[i:i + width]) for i in range(0, len(text), width))


def _tech_hover(node, links) -> str:
    lines = [f"<b>{escape(node.name)}</b>", node.category.value,
             f"{_count(len(links), 'file')} · {_count(sum(len(k.findings) for k in links), 'finding')}"]
    lines += [f"{_wrapped(k.path)}: {_count(len(k.findings), 'finding')}, {k.category.value.lower()}" for k in links]
    if node.resume:
        lines.append(f"<i>{RESUME_NOTE[node.resume]}</i>")
    return "<br>".join(lines)


def _file_hover(path, links, names) -> str:
    lines = [f"<b>{_wrapped(path)}</b>"]
    lines += [f"{escape(names[k.tech])}: {_count(len(k.findings), 'finding')}, {k.category.value.lower()}"
              for k in links]
    if not links:
        lines.append("No technology was traced in this file")
    return "<br>".join(lines)


def graph_figure(graph: EvidenceGraph) -> go.Figure:
    """Technologies on the left, files on the right, one line per technology and file."""
    rows = max(len(graph.technologies), len(graph.files), 1)
    tech_y = dict(zip((t.id for t in graph.technologies), positions(len(graph.technologies) or 1, rows)))
    file_y = dict(zip(graph.files, positions(len(graph.files) or 1, rows)))
    names = {t.id: t.name for t in graph.technologies}
    fig = go.Figure()
    for category, color in COLOR.items():
        x, y = [], []
        for link in graph.links:
            if link.category is category:
                x += [0, 1, None]
                y += [tech_y[link.tech], file_y[link.path], None]
        if x:
            fig.add_scatter(x=x, y=y, mode="lines", name=category.value, hoverinfo="skip",
                            line=dict(color=color, width=2, dash=DASH[category]))

    nodes = graph.technologies
    fig.add_scatter(
        name="technologies", x=[0] * len(nodes), y=[tech_y[t.id] for t in nodes], mode="markers+text",
        text=[("◆ " if t.resume == NAMED else "") + escape(t.name) for t in nodes], textposition="middle left",
        customdata=[t.id for t in nodes], cliponaxis=False,
        hovertext=[_tech_hover(t, [k for k in graph.links if k.tech == t.id]) for t in nodes],
        hovertemplate="%{hovertext}<extra></extra>",
        marker=dict(size=18, color=[COLOR[t.category] for t in nodes],
                    line=dict(color=[INK if t.resume == NAMED else charts.SURFACE for t in nodes], width=3)))

    labels = short_labels(graph.files)
    per_file = {p: [k for k in graph.links if k.path == p] for p in graph.files}
    fig.add_scatter(
        name="files", x=[1] * len(graph.files), y=[file_y[p] for p in graph.files], mode="markers+text",
        text=[escape(clean(labels[p], 40)) for p in graph.files], textposition="middle right", cliponaxis=False,
        hovertext=[_file_hover(p, per_file[p], names) for p in graph.files],
        hovertemplate="%{hovertext}<extra></extra>",
        marker=dict(symbol="square", size=15, color=[FILE_COLOR if per_file[p] else IDLE_COLOR for p in graph.files],
                    line=dict(color=charts.SURFACE, width=2)))

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=INK, size=12),
        height=max(130, rows * ROW_PIXELS + 30), margin=dict(l=118, r=126, t=10, b=10), showlegend=False,
        dragmode=False, hovermode="closest",
        hoverlabel=dict(bgcolor="#2b2527", bordercolor="#5b4f52", font=dict(color=INK), align="left"),
        xaxis=dict(visible=False, range=[0, 1], fixedrange=True),
        yaxis=dict(visible=False, range=[rows, 0], fixedrange=True),
    )
    return fig


def _legend(with_resume: bool) -> str:
    items = [("pl-key-line is-found", "Implementation"), ("pl-key-line is-unknown pl-key-dashed", "Import only"),
             ("pl-key-dot", "Technology"), ("pl-key-square", "File")]
    html = "".join(f'<li><i class="{css}" aria-hidden="true"></i>{label}</li>' for css, label in items)
    if with_resume:
        html += '<li><span aria-hidden="true">◆</span>Named in your resume</li>'
    return f'<ul class="pl-legend">{html}</ul>'


def _link_list(graph: EvidenceGraph, opened: str) -> str:
    """The same connections as the graph, with every path, line and link, using native keyboard controls."""
    items = ""
    for node in graph.technologies:
        links = sorted((k for k in graph.links if k.tech == node.id), key=lambda k: k.path.lower())
        total = sum(len(k.findings) for k in links)
        body = ""
        if node.resume:
            body += f'<p class="pl-resume"><b>Resume:</b> {RESUME_NOTE[node.resume]}</p>'
        for link in links:
            body += (f'<p class="pl-file"><code>{escape(clean(link.path, 300))}</code> · {link.category.value} · '
                     f'{_count(len(link.findings), "finding")}</p>{finding_rows(link.findings[:MAX_LINK_FINDINGS])}')
            if len(link.findings) > MAX_LINK_FINDINGS:
                body += f'<p class="pl-file">{len(link.findings) - MAX_LINK_FINDINGS} more findings are not listed.</p>'
        items += (f'<li class="pl-graph-tech {STYLE[node.category]}" data-tech="{escape(node.id)}">'
                  f'<details{" open" if node.id == opened else ""}><summary><strong>{escape(node.name)}</strong>'
                  f'<span class="pl-chip">{node.category.value}</span>'
                  f'<span class="pl-sum">{_count(len(links), "file")} · {_count(total, "finding")}</span>'
                  f'</summary>{body}</details></li>')
    return f'<ul class="pl-graph-list">{items}</ul>'


def _pick(chart_key: str, focus_key: str):
    """A click on a technology node focuses it. Clicks on files do nothing."""
    for point in st.session_state[chart_key]["selection"]["points"]:
        picked = point.get("customdata")
        if isinstance(picked, str):
            st.session_state[focus_key] = picked
            return


def _empty(title: str, text: str):
    st.html(f'<div class="pl-empty"><strong>{escape(title)}</strong><p>{escape(text)}</p></div>')


def render_evidence_graph(report: RepoReport | None, analysis: SourceAnalysis | None, skills: ResumeSkills | None,
                          waiting: str):
    """Called inside the Proof Lab fragment. `analysis` is only the evidence currently on screen."""
    with st.container(key="pl_graph"):
        st.subheader("Interactive Evidence Graph", anchor="evidence-graph")
        st.caption("Optional. Shows which analyzed files each technology was found in. It needs no resume and "
                   "makes no Gemini call or extra GitHub request.")
        # Drawn on every run, so the choice survives while the evidence below it changes.
        if not st.toggle("Show evidence graph", key=session.widget_key("graph_show")):
            return
        if analysis is None or report is None:
            _empty("No evidence to draw yet",
                   "The file selection changed, so the graph is hidden. Analyze again, or restore the selection."
                   if waiting == "changed" else
                   "Analyze a public repository above, then click Analyze Source Code.")
            return
        names = {t.id: t.name for t in analysis.technologies if t.findings}
        if not names:
            _empty("Nothing to connect",
                   "None of the selected files could be analyzed. The reasons are listed above."
                   if not analysis.analyzed_count else "No technology was traced to any analyzed file.")
            return
        if analysis.skipped_count:
            st.warning(f"Partial graph: {_count(analysis.skipped_count, 'selected file')} could not be analyzed "
                       "and cannot appear here.")

        # Controls belong to one set of evidence, so a new commit or selection starts from the overview.
        evidence = sha1("|".join([report.full_name, analysis.commit_sha, *sorted(analysis.selected)])
                        .encode("utf-8", "surrogatepass")).hexdigest()[:12]
        focus_key = session.widget_key(f"graph_focus_{evidence}")
        focus = st.selectbox("Explore a technology", ["", *sorted(names, key=lambda i: names[i].lower())],
                             format_func=lambda i: names.get(i, OVERVIEW), key=focus_key)
        choice = st.radio("Evidence shown in the graph", list(FILTERS), horizontal=True,
                          key=session.widget_key(f"graph_filter_{evidence}"))
        graph = build_graph(analysis, skills, FILTERS[choice], focus)
        if not graph.links:
            subject = names[focus] if focus else "Any technology"
            st.info(f"{subject} has no file with only an import here." if choice == "Import only"
                    else f"{subject} has no file with implementation evidence here.")
            return

        st.html(_legend(skills is not None))
        chart_key = session.widget_key(f"graph_{evidence}_{focus}_{choice}")
        st.plotly_chart(graph_figure(graph), width="stretch", key=chart_key, config=charts.CONFIG,
                        selection_mode="points", on_select=lambda: _pick(chart_key, focus_key))
        st.caption("Hover or tap a point for paths and counts; select a technology to focus on it. A line means "
                   "the analyzer found that technology in that file. It says nothing about who wrote it or how "
                   "skilled anyone is.")
        st.markdown("#### Connections as a list")
        st.html(_link_list(graph, focus))
