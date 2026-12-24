"""Session state: defaults, full reset, and keeping resume input across source switches.

Streamlit discards a widget's value whenever the widget is not drawn, so anything
that must survive switching between "Upload PDF" and "Paste text" is copied here.
"""
import streamlit as st

PDF_DEFAULTS = {"pdf_hash": None, "pdf_name": "", "pdf_text": "", "pdf_pages": 0, "pdf_error": None}
DEFAULTS = {"analysis": None, "analysis_hash": None, "exports": None, "last_run": 0.0,
            "pasted_text": "", "generation": 0, "proof_report": None, "proof_error": None,
            "source_result": None, "source_error": None, "interview_request": None,
            "interview_evaluation": None, "interview_last_sent": 0.0, **PDF_DEFAULTS}


def init_state():
    for key, val in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = val


def widget_key(name: str) -> str:
    """A reset bumps the generation, so every input is rebuilt empty in the browser."""
    return f"{name}_{st.session_state.generation}"


def reset_session():
    generation = st.session_state.generation + 1
    last_run = st.session_state.last_run  # keep the cooldowns: clearing must not bypass them
    last_sent = st.session_state.interview_last_sent
    st.session_state.clear()
    init_state()
    st.session_state.generation = generation
    st.session_state.last_run = last_run
    st.session_state.interview_last_sent = last_sent


def active_resume() -> str:
    """The resume the matcher is using now: the PDF's text or the pasted text, following the source switch.

    Read from state rather than passed around, so a fragment rerun cannot see an outdated copy.
    """
    if st.session_state.get(widget_key("resume_source"), "Upload PDF") == "Upload PDF":
        return st.session_state.pdf_text
    return st.session_state.get(widget_key("resume_text"), st.session_state.pasted_text)


def clear_pdf():
    for key, val in PDF_DEFAULTS.items():
        st.session_state[key] = val


def on_pdf_change(key: str):
    # Fires only for a user action on the uploader, so an empty value means "removed",
    # not "hidden because the source was switched".
    if st.session_state.get(key) is None:
        clear_pdf()


def remember_pasted_text(key: str):
    st.session_state.pasted_text = st.session_state[key]
