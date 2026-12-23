"""Proof Lab interface. External text is escaped and drawn with st.html (no Markdown processing)."""
from html import escape

import plotly.graph_objects as go
import streamlit as st

from careerlens import charts, session
from careerlens.claim_ui import render_claim_verification
from careerlens.evidence_ui import render_source_evidence
from careerlens.github_client import GitHubError, MAX_URL_CHARS, parse_repo_url
from careerlens.graph_ui import render_evidence_graph
from careerlens.interview_ui import render_interview_defense
from careerlens.proof_models import RepoReport, TreeSummary
from careerlens.repo_analyzer import analyze_repository

CACHE_SECONDS = 600
MAX_BARS = 7
MAX_TREE_LINES = 600


@st.cache_data(ttl=CACHE_SECONDS, max_entries=64, show_spinner=False)
def load_report(owner: str, name: str) -> RepoReport:
    """Public metadata, shared between sessions for ten minutes. Errors are not cached."""
    return analyze_repository(parse_repo_url(f"github.com/{owner}/{name}"))


def _date(value) -> str:
    return f"{value:%d %b %Y}" if value else "Unknown"


def language_chart(report: RepoReport) -> go.Figure:
    shown = report.languages[:MAX_BARS]
    rows = [(x.name, x.percent, x.bytes) for x in shown]
    rest = report.languages[MAX_BARS:]
    if rest:
        rows.append((f"{len(rest)} others", sum(x.percent for x in rest), sum(x.bytes for x in rest)))
    names = [escape(row[0]) for row in rows]  # Plotly reads some HTML in labels
    fig = go.Figure(go.Bar(
        x=[row[1] for row in rows], y=names, orientation="h", marker=dict(color="#d62e48", cornerradius=4),
        text=["<0.1%" if row[1] < 0.1 else f"{row[1]:.1f}%" for row in rows], textposition="outside",
        cliponaxis=False, customdata=[row[2] for row in rows],
        hovertemplate="%{y}<br>%{customdata:,} bytes<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#F4EBDD"),
        height=50 + 36 * len(rows), margin=dict(l=4, r=56, t=4, b=4), bargap=0.45, dragmode=False,
        xaxis=dict(visible=False, range=[0, 100], fixedrange=True),
        yaxis=dict(autorange="reversed", fixedrange=True, automargin=True, ticksuffix="  "),
    )
    return fig


def _header(r: RepoReport) -> str:
    badges = "".join(f'<span class="pl-badge">{label}</span>'
                     for label, on in (("Fork", r.is_fork), ("Archived", r.is_archived), ("Empty", r.is_empty)) if on)
    description = escape(r.description) or "No description provided."
    return (f'<div class="pl-card pl-head"><div class="pl-title">'
            f'<a href="{escape(r.ref.url)}" target="_blank" rel="noopener noreferrer">{escape(r.full_name)}</a>'
            f'{badges}</div><p>{description}</p></div>')


def _facts(r: RepoReport) -> str:
    commit = "No commits"
    if r.latest_commit_sha:
        commit = (f'<a href="{escape(r.ref.url)}/commit/{r.latest_commit_sha}" target="_blank" '
                  f'rel="noopener noreferrer"><code>{r.latest_commit_sha[:10]}</code></a>'
                  f'<small>{_date(r.latest_commit_at)}</small>')
    sources = "Unknown"
    if r.is_empty:
        sources = "0"
    elif r.tree.available:
        sources = f"{r.tree.source_files:,}{'+' if r.tree.truncated else ''}<small>of {r.tree.total_files:,} files</small>"
    items = [("Primary language", escape(r.primary_language) or "Not detected"), ("Source files", sources),
             ("Latest commit", commit), ("Default branch", escape(r.default_branch) or "Unknown"),
             ("Last updated", _date(r.updated_at)), ("Stars", f"{r.stars:,}"), ("Forks", f"{r.forks:,}")]
    return '<dl class="pl-facts">' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in items) + "</dl>"


def _indicators(tree: TreeSummary) -> str:
    cards = []
    for label, found in (("README", tree.readme), ("Tests", tree.tests),
                         ("Dependency files", tree.dependencies), ("CI configuration", tree.ci)):
        if found:
            state, css, detail = "Found", "is-found", ", ".join(found[:2])
            if len(found) > 2:
                detail += f" and {len(found) - 2} more"
        elif tree.complete:
            state, css, detail = "Not found", "is-absent", "No matching file name"
        else:
            state, css, detail = "Unknown", "is-unknown", "The file list is incomplete"
        cards.append(f'<div class="pl-signal {css}"><strong>{label}</strong>'
                     f'<span>{state}</span><p>{escape(detail)}</p></div>')
    return f'<div class="pl-signals">{"".join(cards)}</div>'


def _render_report(r: RepoReport) -> tuple:
    """Returns what render_source_evidence returns: the evidence on screen, or why there is none."""
    evidence = (None, "empty_repo" if r.is_empty else "no_listing")
    st.html(_header(r) + _facts(r))
    if r.is_empty:
        st.info("This repository has no commits yet, so there is no code or file structure to show.")
    else:
        if not r.tree.available:
            st.warning("The file listing is too large to process, so structure and file counts are unavailable.")
        elif r.tree.truncated:
            st.warning("GitHub truncated this file listing. Counts are minimums, and anything not found may still exist.")
        left, right = st.columns(2, gap="large")
        with left:
            st.markdown("#### Language distribution")
            if r.languages:
                st.plotly_chart(language_chart(r), width="stretch", key="pl_languages", config=charts.CONFIG)
                st.caption("Share of code by bytes, as reported by GitHub. It describes the repository, not anyone's skill.")
            else:
                st.caption("GitHub detected no programming languages.")
        with right:
            st.markdown("#### Repository structure")
            if r.tree.available:
                st.html(_indicators(r.tree))
                st.caption("Detected from file names only; contents were not opened.")
        if r.tree.files:
            with st.expander(f"Browse file list ({r.tree.total_files:,} files, {r.tree.total_dirs:,} folders)"):
                st.code("\n".join(r.tree.files[:MAX_TREE_LINES]), language=None, height=360)
                if r.tree.total_files > MAX_TREE_LINES:
                    st.caption(f"Showing the first {MAX_TREE_LINES:,} paths.")
        if r.tree.available:
            evidence = render_source_evidence(r)
    st.caption(f"Fetched {r.fetched_at:%d %b %Y %H:%M} UTC; results are cached for 10 minutes. These are facts "
               "about a public repository. They do not show who wrote the code or how proficient anyone is.")
    return evidence


def _analyze(url: str):
    st.session_state.proof_report = None
    st.session_state.proof_error = None
    st.session_state.source_result = None  # evidence belongs to one repository
    st.session_state.source_error = None
    loading = st.empty()
    loading.html('<div class="pl-loading" role="status"><span>Reading public repository data…</span>'
                 '<i></i><i></i><i></i></div>')
    try:
        ref = parse_repo_url(url)
        st.session_state.proof_report = load_report(ref.owner, ref.name)
    except GitHubError as error:
        st.session_state.proof_error = str(error)
    except Exception:
        st.session_state.proof_error = "Proof Lab hit an unexpected problem. Please try again."
    finally:
        loading.empty()


@st.fragment
def render_proof_lab():
    """A fragment, so using Proof Lab never reruns or disturbs the resume matcher."""
    st.subheader("Proof Lab", anchor="proof-lab")
    st.caption("Optional. Inspect the source evidence in a public GitHub repository, and compare it with the "
               "technologies named in your resume. No GitHub sign-in needed, and Gemini is used only if you ask it to "
               "evaluate an interview answer.")
    st.markdown('<a class="hv-jump" href="#claim-verification" target="_self">Resume Claim Verification ↓</a> '
                '<a class="hv-jump" href="#evidence-graph" target="_self">Evidence Graph ↓</a> '
                '<a class="hv-jump" href="#interview-defense" target="_self">Interview Defense ↓</a>',
                unsafe_allow_html=True)
    with st.form(session.widget_key("proof_form"), border=True):
        url = st.text_input("Public GitHub repository URL", max_chars=MAX_URL_CHARS,
                            placeholder="https://github.com/owner/repository", key=session.widget_key("repo_url"))
        submitted = st.form_submit_button("Analyze Repository", type="primary", width="stretch")
        st.caption("Only the owner and repository name are sent, to api.github.com. Nothing goes to Gemini.")
    if submitted:
        _analyze(url)
    evidence = (None, "no_repo")
    if st.session_state.proof_error:
        st.error(st.session_state.proof_error)
    elif st.session_state.proof_report:
        with st.container(key="pl_report"):
            evidence = _render_report(st.session_state.proof_report)
    else:
        st.html('<div class="pl-empty"><strong>No repository analyzed yet</strong><p>Paste a public repository '
                'address to see its languages, latest commit and project structure.</p></div>')
    skills = render_claim_verification(st.session_state.proof_report, *evidence)
    analysis, waiting = evidence
    render_evidence_graph(st.session_state.proof_report, analysis, skills, waiting)
    render_interview_defense(st.session_state.proof_report, analysis, skills, waiting)
