"""Hirevia AI — entry point. Run: python -m streamlit run app.py"""
import hashlib
import time

import streamlit as st

st.set_page_config(page_title="Hirevia AI | Resume & Job Match Analyzer", page_icon="🎯", layout="wide", initial_sidebar_state="auto")

from careerlens import sidebar, ui, report  # noqa: E402
from careerlens.ai import analyze_resume, get_model_name, AnalysisError  # noqa: E402
from careerlens.config import COOLDOWN_SECONDS, MAX_PDF_BYTES, MAX_JOB_CHARS, MAX_RESUME_CHARS, MIN_JOB_CHARS, MIN_RESUME_CHARS  # noqa: E402
from careerlens.inputs import pdf_to_text, validate_inputs, input_hash, ExtractionError  # noqa: E402
from careerlens.progress import Progress  # noqa: E402
from careerlens import session, proof_ui  # noqa: E402
from careerlens.proof_styles import PROOF_CSS  # noqa: E402
from careerlens.styles import CSS  # noqa: E402
from careerlens.v2_styles import V2_CSS
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(V2_CSS, unsafe_allow_html=True)
st.markdown(PROOF_CSS, unsafe_allow_html=True)
session.init_state()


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
        try:
            st.write("Extracting job requirements and checking resume evidence with Gemini…")
            data = analyze_resume(resume, job)
            st.write("Computing deterministic match metrics and preparing reports…")
            exports = {"pdf": report.build_pdf(data), "md": report.build_markdown(data), "json": report.build_json(data)}
        except Exception:
            status.update(label="Analysis did not finish", state="error", expanded=False)
            raise
        st.session_state.analysis = data
        st.session_state.analysis_hash = digest
        st.session_state.exports = exports
        status.update(label="Analysis complete", state="complete", expanded=False)


def read_pdf(uploaded):
    """Extract a newly uploaded PDF once and remember the outcome."""
    data = uploaded.getvalue()
    digest = hashlib.sha256(data).hexdigest()
    if digest == st.session_state.pdf_hash:
        return
    session.clear_pdf()
    st.session_state.pdf_hash = digest
    st.session_state.pdf_name = uploaded.name
    if len(data) > MAX_PDF_BYTES:
        st.session_state.pdf_error = "PDF exceeds 100 MB."
        return
    try:
        st.session_state.pdf_text, st.session_state.pdf_pages = pdf_to_text(data)
    except ExtractionError as exc:
        st.session_state.pdf_error = str(exc)


def pdf_input() -> str:
    key = session.widget_key("resume_pdf")
    uploaded = st.file_uploader("Upload resume (PDF, max 100 MB)", type=["pdf"], key=key,
                                on_change=session.on_pdf_change, args=(key,),
                                help="Text-based PDFs only. Image scans need OCR, which is not included.")
    if uploaded:
        read_pdf(uploaded)
    if st.session_state.pdf_error:
        if uploaded:
            st.error(f"{st.session_state.pdf_error} You can also switch to Paste text.")
        return ""
    text = st.session_state.pdf_text
    if not text:
        return ""
    if uploaded:
        st.success(f"Extracted {len(text):,} characters from {st.session_state.pdf_pages} page(s).")
    else:
        st.info("Still using your earlier upload. Upload another PDF to replace it.")
        st.text(f"{st.session_state.pdf_name} · {len(text):,} characters")
        st.button("Remove this PDF", on_click=session.clear_pdf)
    with st.expander("Preview extracted text"):
        st.text(text[:5000])
    return text


def pasted_input() -> str:
    key = session.widget_key("resume_text")
    if key not in st.session_state:
        st.session_state[key] = st.session_state.pasted_text
    text = st.text_area("Paste resume text", height=205, max_chars=MAX_RESUME_CHARS, key=key,
                        on_change=session.remember_pasted_text, args=(key,),
                        placeholder="Paste the text from your resume…")
    if st.session_state.pdf_text:
        st.caption("Your uploaded PDF is kept. Switch back to Upload PDF to use it.")
    return text


def missing_requirements(resume: str, job: str, consent: bool) -> list[str]:
    missing = []
    for label, text, minimum in (("resume", resume, MIN_RESUME_CHARS), ("job description", job, MIN_JOB_CHARS)):
        length = len(text.strip())
        if not length:
            missing.append(f"add your {label}")
        elif length < minimum:
            missing.append(f"add {minimum - length} more characters to the {label}")
    if not consent:
        missing.append("tick the consent box")
    return missing


ui.render_hero()
st.markdown('<a class="hv-jump" href="#proof-lab" target="_self">Explore Proof Lab: check a GitHub repository ↓</a>',
            unsafe_allow_html=True)
st.subheader("Analyze", anchor="analyze")
st.caption("Use a text-based resume PDF and paste a relevant job description. Gemini processes submitted text to generate insights.")
left, right = st.columns(2, gap="large")
with left:
    st.markdown("### Resume")
    source = st.radio("Source", ["Upload PDF", "Paste text"], horizontal=True, label_visibility="collapsed",
                      key=session.widget_key("resume_source"))
    resume = pdf_input() if source == "Upload PDF" else pasted_input()
    st.caption(f"{len(resume):,} / {MAX_RESUME_CHARS:,} characters")
with right:
    st.markdown("### Job description")
    job = st.text_area("Job description", height=205, max_chars=MAX_JOB_CHARS,
                       placeholder="Paste the responsibilities, required skills and qualifications…",
                       label_visibility="collapsed", key=session.widget_key("job"))
    st.caption(f"{len(job):,} / {MAX_JOB_CHARS:,} characters")

with st.expander("Privacy and data use", expanded=True):
    st.write(
        "Your resume and job description are sent to Google Gemini for analysis. "
        "This app does not save uploads to a persistent database. "
        "Hirevia AI uses the Gemini API free tier. "
        "Google may use submitted content to improve its products, "
        "and human reviewers may review it, subject to applicable terms. "
        "Please remove personal, sensitive, and confidential information before submitting."
    )
    st.markdown("[Google Gemini API Terms](https://ai.google.dev/gemini-api/terms)")
consent = st.checkbox("I agree to send the supplied resume and job description to Gemini for AI analysis.",
                      key=session.widget_key("consent"))
missing = missing_requirements(resume, job, consent)
analyze_clicked = st.button("✦ Analyze Match", type="primary", width="stretch", disabled=bool(missing))
if missing:
    st.caption("To enable Analyze: " + "; ".join(missing) + ".")
# Always present, so status messages never shift the results below and replay their reveal.
feedback = st.container()
if analyze_clicked:
    with feedback:
        try:
            run_analysis(resume, job)
        except (AnalysisError, ValueError) as exc:
            st.error(f"{exc} Your inputs are still here, so you can try again.")
        except Exception:
            st.error("Report generation failed unexpectedly. Your inputs are still here; try again with shorter text.")

st.divider()
st.subheader("Results", anchor="results")
current_hash = input_hash(resume, job) if resume and job else ""
fresh = st.session_state.analysis is not None and st.session_state.analysis_hash == current_hash
results_state = "ready" if fresh else "outdated" if st.session_state.analysis is not None else "none"
if results_state == "ready":
    with feedback:
        st.markdown('<a class="hv-jump" href="#results" target="_self">View results ↓</a>', unsafe_allow_html=True)
    ui.render_results(st.session_state.analysis, st.session_state.exports)
elif results_state == "outdated":
    if resume.strip() and job.strip():
        st.warning("Your resume or job description changed after analysis. Click Analyze Match again to refresh results.")
    else:
        empty = "resume" if not resume.strip() else "job description"
        st.warning(f"Previous results are hidden because the {empty} is empty. Restore the same text to see them, or analyze new inputs.")
else:
    st.info("Upload or paste a resume and add a job description, then click Analyze Match to see your report.")
st.divider()
proof_ui.render_proof_lab()
progress = Progress(resume_ready=len(resume.strip()) >= MIN_RESUME_CHARS, job_ready=len(job.strip()) >= MIN_JOB_CHARS,
                    analysis_ready=fresh)
sidebar.render_sidebar(progress, get_model_name(), session.reset_session, results_state)
ui.render_footer()
