"""Source evidence section of Proof Lab. Repository text is escaped; source code is never shown."""
from collections import Counter
from html import escape

import plotly.graph_objects as go
import streamlit as st

from careerlens import charts, session
from careerlens.code_analyzer import analyze_isolated
from careerlens.evidence_models import Category, FileAnalysis, Finding, SourceAnalysis, TechnologyResult
from careerlens.proof_models import RepoRef, RepoReport, SourceFile
from careerlens.repo_analyzer import clean
from careerlens.source_fetcher import (MAX_FILES, MAX_TOTAL_BYTES, eligible_files, exclusion_reason, fetch_blob,
                                       suggest_files)
from careerlens.source_intelligence import analyze_selected

MAX_SHOWN_FINDINGS = 25
STYLE = {Category.IMPLEMENTATION: "is-found", Category.IMPORT_ONLY: "is-unknown",
         Category.NONE: "is-absent", Category.UNABLE: "is-absent"}


@st.cache_data(ttl=600, max_entries=256, show_spinner=False)
def _cached_analysis(owner: str, name: str, sha: str) -> dict:
    """Only derived findings are cached; the downloaded bytes are dropped when this returns."""
    return analyze_isolated(fetch_blob(RepoRef(owner=owner, name=name), sha))


def load_file_analysis(ref: RepoRef, file: SourceFile) -> FileAnalysis:
    return FileAnalysis.model_validate(_cached_analysis(ref.owner, ref.name, file.sha))


def evidence_chart(technologies: list[TechnologyResult]) -> go.Figure:
    rows = [(t.name, Counter(f.category for f in t.findings)) for t in technologies if t.findings]
    fig = go.Figure()
    for category, color in ((Category.IMPLEMENTATION, charts.MATCHED), (Category.IMPORT_ONLY, charts.UNCERTAIN)):
        counts = [count[category] for _, count in rows]
        fig.add_bar(name=category.value, x=counts, y=[name for name, _ in rows], orientation="h",
                    marker=dict(color=color, line=dict(color=charts.SURFACE, width=2)),
                    text=[c or "" for c in counts], textposition="inside", insidetextanchor="middle", textangle=0,
                    textfont=dict(color="#111014"), hovertemplate="%{y}<br>" + category.value + ": %{x}<extra></extra>")
    fig.update_layout(
        barmode="stack", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=charts.TEXT),
        height=90 + 36 * len(rows), margin=dict(l=4, r=4, t=4, b=4), bargap=0.4, dragmode=False,
        xaxis=dict(visible=False, fixedrange=True),
        yaxis=dict(autorange="reversed", fixedrange=True, automargin=True, ticksuffix="  "),
        legend=dict(orientation="h", y=0, yanchor="top", x=0, traceorder="normal", itemclick=False,
                    itemdoubleclick=False),
    )
    return fig


def _card(t: TechnologyResult) -> str:
    files = len({f.path for f in t.findings})
    summary = t.note or f"{len(t.findings)} finding(s) in {files} file(s)"
    return (f'<div class="pl-signal pl-tech {STYLE[t.category]}"><strong>{escape(t.name)}</strong>'
            f'<span>{escape(t.category.value)}</span><p>{escape(summary)}</p></div>')


def finding_rows(findings: list[Finding]) -> str:
    rows = "".join(
        f'<li><div class="pl-op"><code>{escape(f.operation)}</code><span>{escape(f.category.value)}</span></div>'
        f'<div class="pl-where">{escape(clean(f.path, 300))} · line {f.line} · rule {escape(f.rule_id)}</div>'
        f'<p>{escape(f.explanation)}</p>'
        f'<a class="pl-source" href="{escape(f.url)}" target="_blank" rel="noopener noreferrer">View source ↗</a></li>'
        for f in findings)
    return f'<ul class="pl-findings">{rows}</ul>'


def _render_analysis(result: SourceAnalysis):
    if result.stopped_early:
        st.warning(f"Partial analysis. {result.stopped_early}")
    elif result.analyzed_count == 0:
        st.warning("None of the selected files could be analyzed. The reasons are listed below.")
    st.html('<div class="pl-counters">'
            f'<div><strong>{result.analyzed_count}</strong><span>Files analyzed</span></div>'
            f'<div><strong>{result.skipped_count}</strong><span>Files skipped</span></div></div>')
    if result.skipped_count:
        st.html('<ul class="pl-skips">' + "".join(
            f"<li><code>{escape(clean(f.path, 300))}</code>: {escape(f.reason)}</li>"
            for f in result.files if not f.analyzed) + "</ul>")

    found = [t for t in result.technologies if t.findings]
    if found:
        st.markdown("#### Evidence distribution")
        st.plotly_chart(evidence_chart(result.technologies), width="stretch", key="pl_evidence_chart",
                        config=charts.CONFIG)
        st.caption("Counts are distinct operations found per file. They do not measure skill or code quality.")

    choice = st.radio("Show evidence category", ["All", *(c.value for c in Category)], horizontal=True,
                      key=session.widget_key("evidence_filter"))
    shown = [t for t in result.technologies if choice in ("All", t.category.value)]
    if not shown:
        st.caption("No technology is in this category.")
    detailed = [t for t in shown if t.findings or t.note]
    if detailed:
        st.html('<div class="pl-signals">' + "".join(map(_card, detailed)) + "</div>")
        for t in detailed:
            if t.findings:
                with st.expander(f"{t.name}: technical details"):
                    st.html(finding_rows(t.findings[:MAX_SHOWN_FINDINGS]))
                    if len(t.findings) > MAX_SHOWN_FINDINGS:
                        st.caption(f"{len(t.findings) - MAX_SHOWN_FINDINGS} more findings are not listed.")
    for category in (Category.NONE, Category.UNABLE):
        names = [t.name for t in shown if t.category is category and not t.note]
        if names:
            st.html(f'<div class="pl-absent"><strong>{category.value}</strong><p>{escape(", ".join(names))}</p></div>')


def render_source_evidence(report: RepoReport) -> tuple[SourceAnalysis | None, str]:
    """Called inside the Proof Lab fragment, below the repository overview.

    Returns the analysis that is on screen, or None and a short code saying why there is none.
    """
    st.markdown("#### Source code evidence")
    files = report.tree.python_files
    options = eligible_files(files)
    if not options:
        st.info("No eligible Python files were found. Source analysis supports Python only in this version.")
        return None, "no_python"
    excluded = Counter(filter(None, map(exclusion_reason, files)))
    coverage = f"{len(options):,} Python file(s) are eligible"
    if excluded:
        coverage += "; excluded: " + ", ".join(f"{n:,} ({reason.lower()})" for reason, n in excluded.most_common())
    if not report.tree.complete:
        coverage += ". GitHub's file list is truncated, so there may be more"
    st.caption(coverage + ".")

    sizes = {f.path: f.size for f in options}
    selected = st.multiselect(
        f"Python files to analyze (up to {MAX_FILES})", list(sizes), max_selections=MAX_FILES,
        default=[f.path for f in suggest_files(files)],
        format_func=lambda p: f"{clean(p, 200)} · {sizes[p] / 1000:.1f} KB",
        key=session.widget_key(f"source_files_{report.ref.owner}_{report.ref.name}_{report.latest_commit_sha}"))
    total = sum(sizes[p] for p in selected)
    too_big = total > MAX_TOTAL_BYTES
    if too_big:
        st.error(f"The selection is {total / 1000:.0f} KB. The limit is {MAX_TOTAL_BYTES // 1000} KB.")
    clicked = st.button("Analyze Source Code", type="primary", width="stretch", key="pl_source_button",
                        disabled=not selected or too_big)
    st.caption("Files are read from GitHub at the commit shown above, parsed without being run, then discarded. "
               "Nothing is sent to Gemini.")

    if clicked:
        st.session_state.source_result = None
        st.session_state.source_error = None
        bar = st.progress(0.0, text=f"Reading file 1 of {len(selected)}…")

        def progress(done, count):
            bar.progress(done / count, text=f"Finished {done} of {count} file(s)")

        try:
            st.session_state.source_result = analyze_selected(report, selected, load_file_analysis, progress)
        except ValueError as error:
            st.session_state.source_error = str(error)
        except Exception:
            st.session_state.source_error = "Source analysis hit an unexpected problem. Please try again."
        finally:
            bar.empty()

    result = st.session_state.source_result
    if st.session_state.source_error:
        st.error(st.session_state.source_error)
        return None, "error"
    if not result or result.commit_sha != report.latest_commit_sha:
        return None, "missing"
    # Old evidence stays in the session but off screen, so restoring the selection needs no new requests.
    # Order is ignored: a file that is removed and picked again moves to the end of the list.
    if set(result.selected) != set(selected):
        st.info("The file selection changed, so the previous evidence is hidden. Analyze again, or restore the "
                "previous selection to see it.")
        return None, "changed"
    with st.container(key="pl_evidence"):
        _render_analysis(result)
        st.caption("Evidence shows what these files contain at this commit. It does not show who wrote them, "
                   "professional experience or proficiency.")
    return result, ""
