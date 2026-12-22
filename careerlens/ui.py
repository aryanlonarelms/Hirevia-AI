"""Reusable page components."""
from html import escape
import streamlit as st
from careerlens.models import Analysis
from careerlens.metrics import compute_coverage
from careerlens import charts

STATUS_CLASS = {"Matched": "is-matched", "Uncertain": "is-uncertain", "Not demonstrated": "is-missing"}
MAX_KEY_GAPS = 4


def render_hero():
    st.markdown('''<section class="hirevia-hero">
      <h1>Hirevia AI</h1>
      <p><b>Smarter Resumes. Better Opportunities.</b><br/>Compare your resume with job requirements, discover your strengths, and identify opportunities to grow — with AI-powered insights.</p>
      <span class="hirevia-pill">AI-powered analysis</span>
      <span class="hirevia-pill">Evidence-based matching</span>
      <span class="hirevia-pill">Personalized career insights</span>
    </section>''', unsafe_allow_html=True)


def _text(value: str) -> str:
    """Escape AI text and flatten line breaks, which would end the HTML block early."""
    return escape(" ".join(value.split()))


def _skill_card(s, status):
    title = _text(s.name)
    category = _text(s.category)
    evidence = _text(s.evidence) or "Not found in the uploaded resume"
    explanation = _text(s.explanation)
    st.markdown(f'''<div class="hirevia-card {STATUS_CLASS.get(status, "")}"><strong>{title}</strong><br/>
      <span class="hirevia-tag">{escape(s.priority)}</span>
      <span class="hirevia-category">{category}</span>
      <span class="hirevia-status">{escape(status)}</span>
      <p><small>Resume evidence:</small><br/>{evidence}</p>
      <p>{explanation}</p></div>''', unsafe_allow_html=True)


def key_gaps(a: Analysis) -> list:
    """Unmatched requirements as (skill, status): Required first, then missing before uncertain."""
    gaps = [(s, "Not demonstrated") for s in a.not_demonstrated] + [(s, "Uncertain") for s in a.uncertain]
    return sorted(gaps, key=lambda gap: gap[0].priority != "Required")


def _render_overview(a: Analysis, m: dict):
    with st.container(key="hv_overview"):
        left, right = st.columns([2, 3], gap="large", vertical_alignment="center")
        with left:
            st.plotly_chart(charts.donut(a), width="stretch", key="hirevia_donut", config=charts.CONFIG)
        with right:
            tiles = "".join(
                f'<div class="hirevia-kpi {STATUS_CLASS[label]}"><div class="label">{label}</div><div class="number">{value}</div></div>'
                for label, value in [("Matched", m["matched"]), ("Uncertain", m["uncertain"]), ("Not demonstrated", m["missing"])])
            headline = (f'{m["matched"]} of {m["total"]} requirements matched' if m["total"]
                        else "No requirements were identified")
            st.markdown(f'''<div class="hv-headline">{headline}</div>
              <p class="hv-lead">{_text(a.summary)}</p>
              <div class="hv-stats-wrap"><div class="hv-stats">{tiles}</div></div>''', unsafe_allow_html=True)
    st.caption("Requirements identified by AI. Skills are classified using resume evidence. Coverage is a simple matched-requirements ratio, not an ATS score or hiring prediction.")


def _render_gaps(a: Analysis, m: dict):
    st.markdown("### Key skill gaps")
    gaps = key_gaps(a)
    if not gaps:
        st.caption("Every identified requirement is matched by your resume." if m["total"]
                   else "Gaps appear here once requirements are identified.")
        return
    items = "".join(
        f'<li class="{STATUS_CLASS[status]}"><div class="hv-gap-name">{_text(s.name)}</div>'
        f'<span class="hirevia-status">{status}</span><span class="hirevia-tag">{escape(s.priority)}</span>'
        f'<p>{_text(s.explanation)}</p></li>'
        for s, status in gaps[:MAX_KEY_GAPS])
    st.markdown(f'<ul class="hv-gaps">{items}</ul>', unsafe_allow_html=True)
    if len(gaps) > MAX_KEY_GAPS:
        st.caption(f"{len(gaps) - MAX_KEY_GAPS} more in the Skill evidence tab.")


def render_results(a: Analysis, exports: dict):
    m = compute_coverage(a)
    _render_overview(a, m)
    with st.container(key="hv_insights"):
        left, right = st.columns(2, gap="large")
        with left:
            _render_gaps(a, m)
        with right:
            st.markdown("### Requirements by category")
            if m["total"]:
                st.plotly_chart(charts.category_bars(a), width="stretch", key="hirevia_bars", config=charts.CONFIG)
                st.caption("Chart data is derived from Gemini's classified job requirements, not hardcoded demo numbers.")
            else:
                st.caption("Categories appear here once requirements are identified.")
    with st.container(key="hv_details"):
        _render_details(a, exports)


def _render_details(a: Analysis, exports: dict):
    tab_match, tab_strengths, tab_edits, tab_roadmap, tab_export = st.tabs(
        ["Skill evidence", "Strengths", "Resume improvements", "Learning roadmap", "Export"])
    with tab_match:
        choice = st.radio("Show", ["All", "Matched", "Uncertain", "Not demonstrated"], horizontal=True, key="skill_filter")
        counts = [("Matched", a.matched), ("Uncertain", a.uncertain), ("Not demonstrated", a.not_demonstrated)]
        for label, skills in counts:
            if choice not in ("All", label):
                continue
            st.markdown(f"#### {label} ({len(skills)})")
            if not skills:
                st.caption("None identified")
            for s in skills:
                _skill_card(s, label)
    with tab_strengths:
        st.markdown("#### Strengths")
        for x in a.strengths:
            st.markdown(f"- {x}")
        if not a.strengths:
            st.info("No strengths were returned.")
    with tab_edits:
        st.markdown("#### Suggested edits")
        st.caption("Use these as guidance; never add accomplishments you cannot verify.")
        for x in a.improvements:
            with st.container(border=True):
                st.caption("Your original")
                st.write(x.original or "No specific line cited")
                st.caption("Suggested revision / action")
                st.write(x.suggested)
                st.caption(x.reason)
        if not a.improvements:
            st.info("No specific edits returned.")
    with tab_roadmap:
        for priority in ("High", "Medium", "Low"):
            subset = [r for r in a.roadmap if r.priority == priority]
            if subset:
                st.markdown(f"#### {priority} priority")
                for r in subset:
                    with st.container(border=True):
                        st.markdown(f"**{r.skill}**")
                        st.write("**Why it matters:**", r.why)
                        st.write("**Starter project:**", r.starter_project)
    with tab_export:
        st.markdown("#### Download your report")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.download_button("Download PDF", data=exports["pdf"], file_name="hirevia_report.pdf", mime="application/pdf", width="stretch")
        with c2:
            st.download_button("Download Markdown", data=exports["md"], file_name="hirevia_report.md", mime="text/markdown", width="stretch")
        with c3:
            st.download_button("Download JSON", data=exports["json"], file_name="hirevia_report.json", mime="application/json", width="stretch")
        for caution in a.caveats:
            st.caption("Note: " + caution)


def render_footer():
    st.markdown('<div class="hirevia-footer">Hirevia AI · Smarter Resumes. Better Opportunities. · AI-assisted career insights · Built with Python, Streamlit & Gemini</div>', unsafe_allow_html=True)
