"""Hirevia AI — entry point. Run: python -m streamlit run app.py"""
import hashlib
import time

import streamlit as st

st.set_page_config(page_title="Hirevia AI | Resume & Job Match Analyzer", page_icon="🎯", layout="wide", initial_sidebar_state="auto")

from careerlens import sidebar, ui, report  # noqa: E402
from careerlens.ai import analyze_resume, get_model_name, AnalysisError  # noqa: E402
from careerlens.config import COOLDOWN_SECONDS, MAX_PDF_BYTES, MAX_JOB_CHARS, MAX_RESUME_CHARS  # noqa: E402
from careerlens.inputs import pdf_to_text, validate_inputs, input_hash, ExtractionError  # noqa: E402
from careerlens.progress import Progress  # noqa: E402
from careerlens.styles import CSS  # noqa: E402
from careerlens.v2_styles import V2_CSS
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(V2_CSS, unsafe_allow_html=True)
DEFAULTS = {"analysis": None, "analysis_hash": None, "exports": None, "last_run": 0.0,
            "pdf_hash": None, "pdf_text": "", "pdf_pages": 0, "pdf_error": None}
for key, val in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = val


def reset_session():
    for key in DEFAULTS:
        st.session_state.pop(key, None)


def run_analysis(resume: str, job: str):
    validate_inputs(resume, job)
    digest = input_hash(resume, job)
    if digest == st.session_state.analysis_hash and st.session_state.analysis is not None:
        st.info("These inputs were already analyzed. Your results are below.")
        return
    elapsed = time.monotonic() - st.session_state.last_run
    if st.session_state.last_run and elapsed < COOLDOWN_SECONDS:
        st.warning(f"Please wait {int(COOLDOWN_SECONDS - elapsed) + 1} seconds before analyzing again.")
        return
    st.session_state.last_run = time.monotonic()
    with st.status("Analyzing resume against job requirements…", expanded=True) as status:
        st.write("Extracting job requirements and checking resume evidence with Gemini…")
        data = analyze_resume(resume, job)
        st.write("Computing deterministic match metrics and preparing reports…")
        exports = {"pdf": report.build_pdf(data), "md": report.build_markdown(data), "json": report.build_json(data)}
        st.session_state.analysis = data
        st.session_state.analysis_hash = digest
        st.session_state.exports = exports
        status.update(label="Analysis complete", state="complete", expanded=False)


ui.render_hero()
st.subheader("Analyze", anchor="analyze")
st.caption("Use a text-based resume PDF and paste a relevant job description. Gemini processes submitted text to generate insights.")
left, right = st.columns(2, gap="large")
with left:
    st.markdown("### Resume")
    source = st.radio("Source", ["Upload PDF", "Paste text"], horizontal=True, label_visibility="collapsed")
    resume = ""
    if source == "Upload PDF":
        uploaded = st.file_uploader("Upload resume (PDF, max 100 MB)", type=["pdf"],
                                    help="Text-based PDFs only. Image scans need OCR, which is not included.")
        if uploaded:
            data = uploaded.getvalue()
            if len(data) > MAX_PDF_BYTES:
                st.error("PDF exceeds 100 MB.")
            else:
                digest = hashlib.sha256(data).hexdigest()
                if digest != st.session_state.pdf_hash:
                    st.session_state.pdf_hash = digest
                    st.session_state.pdf_error = None
                    st.session_state.pdf_text = ""
                    try:
                        st.session_state.pdf_text, st.session_state.pdf_pages = pdf_to_text(data)
                    except ExtractionError as exc:
                        st.session_state.pdf_error = str(exc)
                if st.session_state.pdf_error:
                    st.error(st.session_state.pdf_error)
                else:
                    resume = st.session_state.pdf_text
                    st.success(f"Extracted {len(resume):,} characters from {st.session_state.pdf_pages} page(s).")
                    with st.expander("Preview extracted text"):
                        st.text(resume[:5000])
    else:
        resume = st.text_area("Paste resume text", height=205, max_chars=MAX_RESUME_CHARS,
                              placeholder="Paste the text from your resume…")
    st.caption(f"{len(resume):,} / {MAX_RESUME_CHARS:,} characters")
with right:
    st.markdown("### Job description")
    job = st.text_area("Job description", height=205, max_chars=MAX_JOB_CHARS,
                       placeholder="Paste the responsibilities, required skills and qualifications…",
                       label_visibility="collapsed")
    st.caption(f"{len(job):,} / {MAX_JOB_CHARS:,} characters")

with st.expander("Privacy and data use", expanded=False):
    st.write("Your resume and job description are sent to Google Gemini for analysis when you click Analyze. "
             "This app does not save uploads to a persistent database. Avoid uploading sensitive identity documents. "
             "Review Google's applicable data-handling terms before use.")
consent = st.checkbox("I agree to send the supplied resume and job description to Gemini for AI analysis.")
analyze_clicked = st.button("✦ Analyze Match", type="primary", width="stretch", disabled=not (resume.strip() and job.strip() and consent))
# Always present, so status messages never shift the results below and replay their reveal.
feedback = st.container()
if analyze_clicked:
    with feedback:
        try:
            run_analysis(resume, job)
        except (AnalysisError, ValueError) as exc:
            st.error(str(exc))
        except Exception:
            st.error("Report generation failed unexpectedly. Try again with shorter text.")

st.divider()
st.subheader("Results", anchor="results")
current_hash = input_hash(resume, job) if resume and job else ""
fresh = st.session_state.analysis is not None and st.session_state.analysis_hash == current_hash
if fresh:
    ui.render_results(st.session_state.analysis, st.session_state.exports)
elif st.session_state.analysis is not None:
    st.warning("Your resume or job description changed after analysis. Click Analyze Match again to refresh results.")
else:
    st.info("Upload or paste a resume and add a job description, then click Analyze Match to see your report.")
progress = Progress(resume_ready=len(resume) >= 100, job_ready=len(job) >= 100, analysis_ready=fresh)
sidebar.render_sidebar(progress, get_model_name(), reset_session)
ui.render_footer()
