"""Branded left sidebar."""
import streamlit as st
from careerlens.progress import Progress


def render_sidebar(progress: Progress, model: str, on_reset):
    with st.sidebar:
        st.markdown('''<div class="hirevia-side-brand"><div class="hirevia-logo">H</div>
            <div><div class="hirevia-side-title">Hirevia <span>AI</span></div>
            <div class="hirevia-side-subtitle">Resume and job match analyzer</div></div></div>''', unsafe_allow_html=True)
        st.markdown('''<div class="hirevia-caption" style="letter-spacing:1.5px;font-weight:700;margin-bottom:9px">NAVIGATE</div>
            <div class="hirevia-nav"><a class="active" href="#analyze">⚒ &nbsp; Analyze</a>
            <a href="#results">✣ &nbsp; Results</a></div>''', unsafe_allow_html=True)
        st.markdown('''<div class="hirevia-caption" style="letter-spacing:1.5px;font-weight:700">PROGRESS</div>''', unsafe_allow_html=True)
        st.progress(progress.percent / 100, text=f"{progress.percent}% complete")
        steps = [
            ("Resume uploaded", progress.resume_ready),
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
            st.caption("Upload UI limit: 100 MB. Text-based PDFs only; processing supports at most 30 pages and 24,000 text characters.")
        if st.button("↻ Clear session", use_container_width=True):
            on_reset()
            st.rerun()
