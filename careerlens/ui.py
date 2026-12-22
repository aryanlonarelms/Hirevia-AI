"""Reusable page components."""
from html import escape
import streamlit as st
from careerlens.models import Analysis
from careerlens.metrics import compute_coverage
from careerlens import charts

STATUS_CLASS = {"Matched": "is-matched", "Uncertain": "is-uncertain", "Not demonstrated": "is-missing"}


def render_hero():
    st.markdown('''<section class="hirevia-hero">
      <h1>Hirevia AI</h1>
      <p><b>Smarter Resumes. Better Opportunities.</b><br/>Compare your resume with job requirements, discover your strengths, and identify opportunities to grow — with AI-powered insights.</p>
      <span class="hirevia-pill">AI-powered analysis</span>
      <span class="hirevia-pill">Evidence-based matching</span>
      <span class="hirevia-pill">Personalized career insights</span>
    </section>''', unsafe_allow_html=True)


def _skill_card(s, status):
    title = escape(s.name)
    category = escape(s.category)
    evidence = escape(s.evidence or "Not found in the uploaded resume")
    explanation = escape(s.explanation)
    st.markdown(f'''<div class="hirevia-card {STATUS_CLASS.get(status, "")}"><strong>{title}</strong><br/>
      <span class="hirevia-tag">{escape(s.priority)}</span>
      <span class="hirevia-category">{category}</span>
      <span class="hirevia-status">{escape(status)}</span>
      <p><small>Resume evidence:</small><br/>{evidence}</p>
      <p>{explanation}</p></div>''', unsafe_allow_html=True)


def render_results(a: Analysis, exports: dict):
    m = compute_coverage(a)
    st.markdown(f'<div class="hirevia-summary">{escape(a.summary)}</div>', unsafe_allow_html=True)
    st.caption("Requirements identified by AI. Skills are classified using resume evidence. Coverage is a simple matched-requirements ratio, not an ATS score or hiring prediction.")
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Requirements coverage", "Matched", "Uncertain", "Not demonstrated"],
                                 [f"{m['coverage']}%", m["matched"], m["uncertain"], m["missing"]]):
        with col:
            st.markdown(f'<div class="hirevia-kpi {STATUS_CLASS.get(label, "")}"><div class="label">{label}</div><div class="number">{value}</div></div>', unsafe_allow_html=True)
    st.markdown("### Match status")
    left, right = st.columns(2)
    with left:
        st.plotly_chart(charts.donut(a), use_container_width=True, key="hirevia_donut")
    with right:
        st.markdown("#### Requirements by category")
        st.plotly_chart(charts.category_bars(a), use_container_width=True, key="hirevia_bars")
    st.caption("Chart data is derived from Gemini's classified job requirements, not hardcoded demo numbers.")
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
            st.download_button("Download PDF", data=exports["pdf"], file_name="hirevia_report.pdf", mime="application/pdf", use_container_width=True)
        with c2:
            st.download_button("Download Markdown", data=exports["md"], file_name="hirevia_report.md", mime="text/markdown", use_container_width=True)
        with c3:
            st.download_button("Download JSON", data=exports["json"], file_name="hirevia_report.json", mime="application/json", use_container_width=True)
        for caution in a.caveats:
            st.caption("Note: " + caution)


def render_footer():
    st.markdown('<div class="hirevia-footer">Hirevia AI · Smarter Resumes. Better Opportunities. · AI-assisted career insights · Built with Python, Streamlit & Gemini</div>', unsafe_allow_html=True)
