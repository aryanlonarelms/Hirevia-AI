"""Session-only interview. Navigation and the optional clock never call the evaluator."""
from collections.abc import Callable
from dataclasses import dataclass, field
from math import ceil
from secrets import token_hex
from time import monotonic

import streamlit as st

from careerlens import session
from careerlens.answer_models import Evaluation
from careerlens.answer_ui import ANSWER_STARTERS, _feedback_html, render_answer_editor
from careerlens.interview_dashboard import render_dashboard
from careerlens.interview_questions import Question
from careerlens.interview_summary import summarize

TARGETS = {"Off": 0, "1 min": 60, "2 min": 120, "3 min": 180}


@dataclass(frozen=True)
class Response:
    answer: str
    feedback: Evaluation | None


@dataclass
class Interview:
    request: str
    target_seconds: int
    run_id: str = field(default_factory=lambda: token_hex(12))
    responses: list[Response] = field(default_factory=list)
    started: float = field(default_factory=lambda: monotonic())

    @property
    def turn(self) -> str:
        return f"mock_{self.run_id}_{len(self.responses)}"

    def save(self, answer: str, feedback: Evaluation | None):
        self.responses.append(Response(answer, feedback if answer.strip() else None))
        self.started = monotonic()


def clear_mock():
    st.session_state.pop("mock_interview", None)
    st.session_state.pop("mock_evaluation", None)


@st.fragment(run_every=1)
def _clock(turn: str):
    # Only this caption refreshes. An old timer must never draw over another turn.
    run = st.session_state.get("mock_interview")
    if not run or run.turn != turn:
        return
    left = ceil(run.started + run.target_seconds - monotonic())
    if left > 0:
        st.caption(f"Time remaining · {left // 60}:{left % 60:02d}")
    else:
        st.caption("Time target reached. Finish at your own pace.")


def _review(run: Interview, questions: list[Question]):
    summary = summarize(questions[0].technology, questions[0].level, [
        (q.category, bool(r.answer.strip()), r.feedback)
        for q, r in zip(questions, run.responses, strict=True)
    ])
    total = len(questions)
    st.progress(1.0, text=f"Interview complete · {total} of {total}")
    st.success(f"{summary.answered} answered · {total - summary.answered} skipped · {summary.evaluated} evaluated")
    render_dashboard(summary, run.run_id)
    st.markdown("#### Question review")
    for number, (question, reply, turn) in enumerate(zip(questions, run.responses, summary.turns), 1):
        status = turn.status if turn.percent is None else f"Evaluated · {turn.percent}%"
        with st.expander(f"Q{number} · {question.category} · {status}"):
            st.text(question.text)
            if reply.answer.strip():
                st.markdown("**Your answer**")
                st.text(reply.answer)
            else:
                st.markdown("**How to start**")
                st.text(ANSWER_STARTERS.get(question.category, "I would start by …"))
                st.markdown("**Points to cover**")
                for point in question.guidance:
                    st.text(f"• {point}")
            if reply.feedback is not None:
                st.html(_feedback_html(reply.feedback))
    st.button("Clear mock & start over", on_click=clear_mock, key=run.turn + "_restart", width="stretch")


def render_mock(questions: list[Question], request: str, card: Callable[[int, Question], str]):
    run = st.session_state.get("mock_interview")
    if run and run.request != request:
        clear_mock()
        st.info("Interview settings or evidence changed. Start a fresh interview below.")
        run = None
    if not questions:
        clear_mock()
        st.info("Analyze a file with implementation evidence first.")
        return

    total = len(questions)
    if not run:
        st.markdown(f"#### Mock interview · {total} questions")
        st.caption("Answer one question at a time. You can review skipped questions at the end. "
                   "The timer never submits an answer.")
        minutes = st.radio("Time target per question", tuple(TARGETS),
                           horizontal=True, key=session.widget_key("mock_target"))
        if st.button("Start mock interview", type="primary", width="stretch", key="pl_mock_start"):
            st.session_state.mock_interview = Interview(request, TARGETS[minutes])
            st.rerun()
        return

    index = len(run.responses)
    if index == total:
        _review(run, questions)
        return

    question = questions[index]
    st.progress(index / total, text=f"Question {index + 1} of {total} · {index} completed")
    # Give each question its own container, independent of the ticking fragment.
    with st.container(key=run.turn + "_question"):
        st.html(f'<ol class="pl-questions">{card(index + 1, question)}</ol>')
    if run.target_seconds:
        _clock(run.turn)
    answer, feedback = render_answer_editor(question, run.turn, mock=True)

    st.caption("Save keeps your answer in this session. To skip, leave the box empty and select Skip.")
    last = index + 1 == total
    save, skip = st.columns([2, 1])
    if save.button("Save & finish" if last else "Save & next", key=run.turn + "_save", width="stretch"):
        if answer.strip():
            run.save(answer, feedback)
            st.session_state.pop("mock_evaluation", None)
            st.rerun()
        st.warning("Write an answer first or choose Skip.")
    if skip.button("Skip & finish" if last else "Skip question", key=run.turn + "_skip", width="stretch"):
        if answer.strip():
            st.warning("Save your answer or clear the text before skipping.")
        else:
            run.save("", None)
            st.session_state.pop("mock_evaluation", None)
            st.rerun()

    st.caption("Changing the evidence, settings or mode, or hiding practice clears mock progress.")
    with st.expander("End interview early"):
        st.button("Discard mock interview", key=run.turn + "_end", on_click=clear_mock)
