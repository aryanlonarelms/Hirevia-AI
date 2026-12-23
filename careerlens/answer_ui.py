"""Answer one generated question and get AI practice feedback. All text from outside is escaped.

Individual practice and the current mock question have separate records and share one cooldown.
Gemini is called only on an explicit click. The editor returns feedback only for the matching answer.
"""
from hashlib import sha256
from html import escape
from time import monotonic

import streamlit as st

from careerlens import session
from careerlens.answer_evaluation import MAX_ANSWER_CHARS, EvaluationError, evaluate_answer, request_payload
from careerlens.answer_models import DIMENSIONS, Evaluation
from careerlens.config import COOLDOWN_SECONDS
from careerlens.interview_questions import Question

UNFINISHED = "The evaluation did not finish. Submit again to retry."


# These sentence starters are examples for the empty editor only. Never prefill an answer.
ANSWER_STARTERS = {
    "Technical concepts": "This line does … For example, … I would check this by …",
    "Implementation explanation": "Before this step, … This line uses … The result is then …",
    "Design decisions": "I would choose … because … The trade-off is … Another option is …",
    "Debugging": "I would reproduce it by … Then I would check … To confirm the fix, I would …",
    "Optimization": "First I would measure … Then I would change … I would compare …",
}


def _digest(*parts: str) -> str:
    return sha256("\0".join(parts).encode("utf-8", "surrogatepass")).hexdigest()


def _points(title: str, items: list[str], none: str) -> str:
    body = "".join(f"<li>{escape(item)}</li>" for item in items[:8])
    return (f'<div class="pl-fb"><h5>{title}</h5>'
            f'{f"<ul>{body}</ul>" if body else f"<p>{none}</p>"}</div>')


def _feedback_html(result: Evaluation) -> str:
    bars = "".join(
        f'<li><span>{label}</span><strong>{getattr(result, name)}/10</strong>'
        f'<div class="pl-bar" role="progressbar" aria-label="{label}" aria-valuemin="0" aria-valuemax="10" '
        f'aria-valuenow="{getattr(result, name)}"><i style="width:{getattr(result, name) * 10}%"></i></div></li>'
        for name, label in DIMENSIONS)
    return (
        '<div class="pl-feedback">'
        '<p class="pl-ai-note">AI-generated practice feedback. Not a hiring recommendation, and it may be wrong.</p>'
        f'<div class="pl-overall"><strong>{result.overall_percent}%</strong>'
        '<span>Overall practice score: the four marks below, weighted equally</span></div>'
        f'<ul class="pl-scores">{bars}</ul>'
        f'<div class="pl-fb"><h5>Overall feedback</h5><p>{escape(result.overall_feedback)}</p></div>'
        + _points("Strengths", result.strengths, "None noted.")
        + _points("Missing concepts", result.missing_concepts, "None noted.")
        + _points("Technical corrections", result.technical_corrections, "No corrections noted.")
        + f'<div class="pl-fb"><h5>Follow-up question</h5><p>{escape(result.follow_up_question)}</p></div>'
        f'<details class="pl-fb"><summary>Improved sample answer</summary>'
        f'<p class="pl-sample">{escape(result.improved_answer)}</p></details></div>')


def _submit(slot, question: Question, answer: str, identity: str, submission: str, record_key: str):
    """Runs only on a click."""
    record = st.session_state.get(record_key)
    if not answer.strip():
        st.warning("Write an answer first.")
        return
    if record and record["submission"] == submission and record["result"]:
        st.info("This exact answer has already been evaluated. Change it to evaluate again.")
        return
    wait = COOLDOWN_SECONDS - (monotonic() - st.session_state.interview_last_sent)
    if st.session_state.interview_last_sent and wait > 0:
        st.warning(f"Please wait {int(wait) + 1} seconds before evaluating again.")
        return
    slot.button("Evaluating…", disabled=True, width="stretch", key="pl_evaluate_busy")  # no second click
    # Stored before the request and only filled in afterwards, so a rerun cannot lose the reply or send it
    # twice. The cooldown starts after the record: an interruption between the two leaves a retry possible.
    record = {"identity": identity, "submission": submission, "answer": answer, "result": None, "error": UNFINISHED}
    with st.spinner("Gemini is reviewing your answer…"):
        st.session_state[record_key] = record
        st.session_state.interview_last_sent = monotonic()
        try:
            record["result"], record["error"] = evaluate_answer(question, answer), ""
        except EvaluationError as error:
            record["error"] = str(error)
        except Exception:
            record["error"] = "The evaluation hit an unexpected problem. Submit again to retry."
    st.rerun()  # draws the one real button again; a second button here would ignore its first click


def render_answer_practice(questions: list[Question], request: str):
    """Called below the generated questions. `request` identifies the evidence they came from."""
    st.markdown("#### Practise answering")
    st.caption("Optional, and separate from the questions above: this step sends your answer to Google Gemini.")
    number = st.selectbox("Question to answer", range(len(questions)),
                          format_func=lambda i: f"Q{i + 1} · {questions[i].category}",
                          key=session.widget_key(f"interview_pick_{request[:12]}"))
    question = questions[number]
    st.html(f'<div class="pl-picked"><span class="pl-chip">{escape(question.level)} difficulty</span>'
            f'<p><b>Q{number + 1}.</b> {escape(question.text)}</p></div>')

    render_answer_editor(question, request)


def render_answer_editor(question: Question, request: str, *, mock: bool = False) -> tuple[str, Evaluation | None]:
    """Reuse the same preview, explicit consent, validation, error UI and rate limit for both modes."""
    record_key = "mock_evaluation" if mock else "interview_evaluation"
    identity = _digest(request, question.text)
    suffix = f"_{identity[:16]}" if mock else ""
    key = session.widget_key(f"interview_answer_{identity[:16]}")
    record = st.session_state.get(record_key)
    if key not in st.session_state:
        st.session_state[key] = record["answer"] if record and record["identity"] == identity else ""
    answer = st.text_area("Your answer", key=key, height=180, max_chars=MAX_ANSWER_CHARS,
                          placeholder=ANSWER_STARTERS.get(question.category, "I would start by …"))
    st.caption(f"{len(answer):,} / {MAX_ANSWER_CHARS:,} characters. Do not include passwords, API keys, personal "
               "details or anything confidential.")

    with st.expander("Exactly what is sent to Gemini"):
        st.caption("The text below, together with this app's fixed scoring instructions. File names, line "
                   "numbers, the repository, your resume and the job description are not added. Library call names "
                   "taken from the code are part of the question, and anything you type is sent as written.")
        st.code(request_payload(question, answer), language="json", wrap_lines=True)
    consent = st.checkbox("I agree to send this question, its guidance and my answer to Google Gemini.",
                          key=session.widget_key("interview_consent" + suffix))
    slot = st.empty()
    clicked = slot.button("Evaluate my answer", type="primary", width="stretch", disabled=not consent,
                          key="pl_evaluate_button" + suffix)
    submission = _digest(identity, answer if mock else answer.strip())
    if clicked and consent:
        _submit(slot, question, answer, identity, submission, record_key)

    record = st.session_state.get(record_key)
    if not record or record["identity"] != identity:
        return answer, None
    if record["submission"] != submission:
        st.caption("Your answer has changed since it was evaluated. Evaluate it again for new feedback.")
    elif record["result"]:
        st.html(_feedback_html(record["result"]))
        return answer, record["result"]
    else:
        st.error(f"{record['error']} Your answer is still here.")
    return answer, None
