"""Interview Defense section of Proof Lab. Repository text is escaped.

Questions are rebuilt on every run. A fingerprint binds them to the selected inputs, so a change
to the repository, commit, files, evidence, resume, technology or level hides them.
"""
from hashlib import sha256
from html import escape

import streamlit as st

from careerlens import session
from careerlens.answer_ui import render_answer_practice
from careerlens.claim_models import ResumeSkills
from careerlens.evidence_models import SourceAnalysis, TechnologyResult
from careerlens.interview_questions import Question, generate_questions, practice_technologies
from careerlens.mock_interview import clear_mock, render_mock
from careerlens.proof_models import RepoReport
from careerlens.question_bank import LEVELS
from careerlens.repo_analyzer import clean

LEVEL_STYLE = dict(zip(LEVELS, ("is-found", "is-unknown", "is-absent")))


def _fingerprint(report: RepoReport, analysis: SourceAnalysis, technology: TechnologyResult, level: str,
                 resume: str) -> str:
    parts = [report.full_name, analysis.commit_sha, *sorted(analysis.selected), technology.model_dump_json(),
             level, resume]
    return sha256("\0".join(parts).encode("utf-8", "surrogatepass")).hexdigest()


def _card(number: int, question: Question) -> str:
    points = "".join(f"<li>{escape(point)}</li>" for point in question.guidance)
    return (f'<li class="pl-q {LEVEL_STYLE[question.level]}">'
            f'<div class="pl-q-head"><span class="pl-chip">{escape(question.level)}</span>'
            f'<span>{escape(question.technology)} · {escape(question.category)}</span></div>'
            f'<p class="pl-q-text"><b>Q{number}.</b> {escape(question.text)}</p>'
            f'<p class="pl-q-why"><b>Why this question:</b> {escape(question.why)}</p>'
            f'<a class="pl-source" href="{escape(question.url)}" target="_blank" rel="noopener noreferrer">'
            f'{escape(clean(question.path, 300))} · line {question.line} ↗</a>'
            f'<details><summary>Answer guidance</summary><ul>{points}</ul></details></li>')


def _empty(title: str, text: str):
    st.html(f'<div class="pl-empty"><strong>{escape(title)}</strong><p>{escape(text)}</p></div>')


def render_interview_defense(report: RepoReport | None, analysis: SourceAnalysis | None,
                             skills: ResumeSkills | None, waiting: str):
    """Called inside the Proof Lab fragment. `analysis` is only the evidence currently on screen."""
    with st.container(key="pl_interview"):
        st.subheader("Interview Defense", anchor="interview-defense")
        st.caption("Optional. Practise explaining code in this repository. Questions are written from the evidence "
                   "above inside this app, with no AI or extra GitHub request. Gemini is used only if you ask it to "
                   "evaluate an answer.")
        if not st.toggle("Show interview practice", key=session.widget_key("interview_show")):
            clear_mock()
            return
        if analysis is None or report is None:
            clear_mock()
            _empty("No evidence to ask about yet",
                   "The file selection changed, so questions are hidden. Analyze again, or restore the selection."
                   if waiting == "changed" else
                   "Analyze a public repository above, then click Analyze Source Code.")
            return

        available = {t.id: t for t in practice_technologies(analysis, skills)}
        imported = [t.name for t in analysis.technologies if t.findings and t.id not in available]
        if imported:
            st.caption(f"No questions for {', '.join(imported)}: imported, but no use was traced.")
        if not available:
            clear_mock()
            _empty("No implementation evidence",
                   "Questions need code that uses a technology. Select files that do, then analyze again.")
            return

        named = {s.key for s in skills.claimed} if skills else set()
        choice = st.selectbox("Technology to practise", list(available),
                              format_func=lambda i: available[i].name + (" ◆ in your resume" if i in named else ""),
                              key=session.widget_key("interview_technology"))
        level = st.radio("Difficulty", LEVELS, horizontal=True, key=session.widget_key("interview_level"))
        technology = available[choice]
        request = _fingerprint(report, analysis, technology, level, session.active_resume())
        mode = st.radio("Practice mode", ("Individual questions", "Mock interview"),
                        horizontal=True, key=session.widget_key("interview_mode"))
        if mode == "Mock interview":
            render_mock(generate_questions(technology, level, skills), request, _card)
            return
        clear_mock()
        if st.button("Generate questions", type="primary", width="stretch", key="pl_interview_button"):
            st.session_state.interview_request = request
        if st.session_state.interview_request != request:
            st.caption("Choose a technology and difficulty, then generate questions.")
            return

        questions = generate_questions(technology, level, skills)
        st.html(f'<ol class="pl-questions">{"".join(_card(n, q) for n, q in enumerate(questions, 1))}</ol>')
        st.caption("These questions do not assume you wrote this code. If you did not, say so and explain how you "
                   "understand it. Guidance lists points to discuss, not a model answer.")
        render_answer_practice(questions, request)
