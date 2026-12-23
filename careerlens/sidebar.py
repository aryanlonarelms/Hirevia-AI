"""Branded left sidebar."""
import streamlit as st
from careerlens.progress import Progress


def _navigation(results_state: str) -> str:
    """Highlight the workflow step the user is on. Scroll position is not tracked."""
    def link(anchor, label, note, current):
        attrs = ' class="current" aria-current="step"' if current else ""
        return f'<a href="#{anchor}" target="_self"{attrs}>{label}<small>{note}</small></a>'

    ready = results_state == "ready"
    analyze = link("analyze", "Analyze", "Done" if ready else "Current step", not ready)
    if results_state == "none":
        results = '<span class="locked" aria-disabled="true">Results<small>Not ready yet</small></span>'
    else:
        results = link("results", "Results", "Ready to review" if ready else "Outdated", ready)
    return ('<div class="hirevia-caption" style="letter-spacing:1.5px;font-weight:700;margin-bottom:9px">NAVIGATE</div>'
            f'<nav class="hirevia-nav">{analyze}{results}{link("proof-lab", "Proof Lab", "Optional", False)}</nav>')


def render_sidebar(progress: Progress, model: str, on_reset, results_state: str):
    with st.sidebar:
        st.markdown('''<div class="hirevia-side-brand"><div class="hirevia-logo">H</div>
            <div><div class="hirevia-side-title">Hirevia <span>AI</span></div>
            <div class="hirevia-side-subtitle">Resume and job match analyzer</div></div></div>''', unsafe_allow_html=True)
        st.markdown(_navigation(results_state), unsafe_allow_html=True)
        st.markdown('''<div class="hirevia-caption" style="letter-spacing:1.5px;font-weight:700">RESUME MATCH PROGRESS</div>''', unsafe_allow_html=True)
        st.progress(progress.percent / 100, text=f"{progress.percent}% complete")
        steps = [
            ("Resume added", progress.resume_ready),
            ("Job description added", progress.job_ready),
            ("AI analysis complete", progress.analysis_ready),
        ]
        html = ""
        for idx, (name, done) in enumerate(steps):
            cls = "done" if done else "current" if idx == 0 or all(s[1] for s in steps[:idx]) else ""
            symbol = "✓" if done else str(idx + 1)
            html += f'<div class="hirevia-step"><span class="hirevia-dot {cls}">{symbol}</span>{name}</div>'
        st.markdown(html, unsafe_allow_html=True)
        st.divider()
        st.caption(f"Model: {model}")
        with st.expander("Privacy and limits"):
            st.caption("Resume text and job description are sent to Gemini to generate analysis. Do not upload highly sensitive documents. Files are processed in memory; no persistent resume database is used.")
            st.caption("Interview practice: if you ask for an evaluation and agree, the question, its guidance and your answer are sent to Gemini. They are kept only for this browser session.")
            st.caption("Upload UI limit: 100 MB. Text-based PDFs only; processing supports at most 30 pages and 24,000 text characters.")
        st.button("↻ Clear session", width="stretch", on_click=on_reset)
