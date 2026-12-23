"""Offline Streamlit integration tests using a fixed repository and a mock evaluator."""
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from careerlens import answer_ui, mock_interview
from careerlens.answer_evaluation import EvaluationError
from careerlens.answer_models import Evaluation

APP = """
import streamlit as st
from datetime import datetime, timezone
from careerlens import session
from careerlens.evidence_models import Category, Finding, SourceAnalysis, TechnologyResult
from careerlens.interview_ui import render_interview_defense
from careerlens.proof_models import RepoRef, RepoReport
session.init_state()
st.button("Clear session", on_click=session.reset_session)
report = RepoReport(ref=RepoRef(owner="fixture", name="demo"), full_name="fixture/demo",
                    fetched_at=datetime.now(timezone.utc))
use = Category.IMPLEMENTATION
finding = Finding(technology="Streamlit", category=use, path="private_path.py", line=731,
                  operation="streamlit.button()", explanation="button", rule_id="STREAMLIT.CALL",
                  url="https://github.com/fixture/demo/blob/main/private_path.py#L731")
technology = TechnologyResult(id="streamlit", name="Streamlit", category=use, findings=[finding])
analysis = SourceAnalysis(commit_sha=st.session_state.get("sha", "a"*40), selected=[finding.path],
                          files=[], technologies=[technology])
@st.fragment
def lab():
    render_interview_defense(report, analysis, None, "")
lab()
"""


class MockInterviewTests(unittest.TestCase):
    def setUp(self):
        fake = patch.object(answer_ui, "evaluate_answer", return_value=Evaluation(
            technical_accuracy=9, conceptual_understanding=9, clarity=10, completeness=7,
            overall_feedback="Useful example", strengths=[], missing_concepts=[], technical_corrections=[],
            improved_answer="Example answer", follow_up_question="How would you test this?"))
        self.evaluate = fake.start()
        self.addCleanup(fake.stop)
        self.at = AppTest.from_string(APP, default_timeout=15).run()
        self.widget("toggle", "Show interview practice").set_value(True).run()

    def widget(self, kind, label):
        self.assertFalse(self.at.exception)
        return next(w for w in getattr(self.at, kind) if w.label == label)

    def click(self, label):
        self.widget("button", label).click().run()
        self.assertFalse(self.at.exception)

    def start(self, timer=False):
        self.widget("radio", "Practice mode").set_value("Mock interview").run()
        if timer:
            self.widget("radio", "Time target per question").set_value("1 min").run()
        self.click("Start mock interview")

    def write(self, answer):
        self.widget("text_area", "Your answer").input(answer).run()

    def submit(self):
        self.at.checkbox[0].check().run()
        self.click("Evaluate my answer")

    def current(self):
        return self.at.session_state["mock_interview"]

    def test_five_questions_and_restart_without_a_call(self):
        self.start()
        for i in range(5):
            self.assertEqual(len(self.current().responses), i)
            self.assertEqual(len(self.at.text_area), 1)
            self.assertEqual(self.at.text_area[0].value, "")
            self.assertFalse(self.at.checkbox[0].value)
            if i == 2:
                self.click("Skip question")
            else:
                self.write(f"answer {i}")
                self.click("Save & finish" if i == 4 else "Save & next")
        self.assertIn("4 answered · 1 skipped · 0 evaluated", self.at.success[0].value)
        self.assertEqual(len(self.at.text_area), 0)
        self.assertEqual(len(self.at.expander), 5)
        self.assertTrue(all(r.feedback is None for r in self.current().responses))
        self.click("Clear mock & start over")
        self.assertNotIn("mock_interview", self.at.session_state)
        self.click("Start mock interview")
        self.assertEqual(self.current().responses, [])
        self.evaluate.assert_not_called()

    def test_each_turn_requires_its_own_click_and_consent(self):
        self.start()
        self.write("test answer")
        self.assertTrue(self.widget("button", "Evaluate my answer").disabled)
        self.assertIn("streamlit.button()", self.at.code[0].value)
        self.assertNotIn("private_path", self.at.code[0].value)
        self.evaluate.assert_not_called()
        self.submit()
        self.at.run()
        self.click("Save & next")
        self.assertEqual(self.current().responses[0].feedback.overall_percent, 88)
        self.assertFalse(self.at.checkbox[0].value)
        self.assertTrue(self.widget("button", "Evaluate my answer").disabled)
        self.assertNotIn("mock_evaluation", self.at.session_state)
        self.assertIsNone(self.at.session_state["interview_evaluation"])
        self.evaluate.assert_called_once()

    def test_edited_answer_does_not_inherit_a_score(self):
        self.start()
        self.write("first")
        self.submit()
        self.write("changed")
        self.click("Save & next")
        self.assertEqual(self.current().responses[0], mock_interview.Response("changed", None))
        self.evaluate.assert_called_once()

    def test_failure_preserves_answer_and_can_continue(self):
        self.evaluate.side_effect = EvaluationError("Trial unavailable")
        self.start()
        self.write("draft")
        self.submit()
        self.assertIn("Trial unavailable", self.at.error[0].value)
        self.assertEqual(self.at.text_area[0].value, "draft")
        self.click("Save & next")
        self.assertIsNone(self.current().responses[0].feedback)
        self.evaluate.assert_called_once()

    def test_no_accidental_skip_or_empty_save(self):
        self.start()
        self.click("Save & next")
        self.assertEqual(self.current().responses, [])
        self.write("in progress")
        self.click("Skip question")
        self.assertEqual(self.current().responses, [])
        self.assertEqual(self.at.text_area[0].value, "in progress")
        self.evaluate.assert_not_called()

    @patch.object(mock_interview, "_countdown")
    def test_time_target_is_advisory(self, timer):
        with patch.object(mock_interview, "monotonic", return_value=100) as clock:
            self.start(timer=True)
            timer.assert_called_with(key=self.current().turn + "_clock", data={"remaining_ms": 60000})
            first_turn = self.current().turn
            clock.return_value = 114.25
            self.write("draft")
            timer.assert_called_with(key=first_turn + "_clock", data={"remaining_ms": 45750})
            timer.reset_mock()
            clock.return_value = 162
            self.write("still here")
            timer.assert_not_called()
            self.assertTrue(any("Time target reached" in item.value for item in self.at.caption))
            self.assertEqual(self.current().responses, [])
            self.click("Save & next")
            self.assertNotEqual(self.current().turn, first_turn)
            timer.assert_called_with(key=self.current().turn + "_clock", data={"remaining_ms": 60000})
        self.evaluate.assert_not_called()

    @patch.object(mock_interview, "_countdown")
    def test_each_skip_has_its_own_timer_and_review_has_none(self, timer):
        self.start(timer=True)
        turns = set()
        for _ in range(4):
            turns.add(timer.call_args.kwargs["key"])
            self.click("Skip question")
        turns.add(timer.call_args.kwargs["key"])
        self.assertEqual(len(turns), 5)
        self.click("Skip & finish")
        # The button click still executes the final question before rerunning.
        timer.reset_mock()
        self.at.run()
        self.assertFalse(self.at.exception)
        timer.assert_not_called()
        self.assertEqual(len(self.current().responses), 5)
        self.evaluate.assert_not_called()

    def test_context_change_clears_old_mock(self):
        self.start()
        self.write("private")
        self.submit()
        self.at.session_state["sha"] = "b"*40
        self.at.run()
        self.assertNotIn("mock_interview", self.at.session_state)
        self.assertNotIn("mock_evaluation", self.at.session_state)
        self.assertEqual(len(self.at.text_area), 0)
        self.evaluate.assert_called_once()

    def test_session_reset_keeps_cooldown(self):
        self.start()
        self.write("private")
        self.submit()
        self.click("Clear session")
        self.assertNotIn("mock_interview", self.at.session_state)
        self.assertNotIn("mock_evaluation", self.at.session_state)
        self.assertGreater(self.at.session_state["interview_last_sent"], 0)
        self.evaluate.assert_called_once()

    def test_original_practice_still_works(self):
        self.click("Generate questions")
        self.assertEqual(len(self.widget("selectbox", "Question to answer").options), 5)
        self.write("single")
        self.submit()
        self.start()
        self.write("mock")
        self.click("Discard mock interview")
        self.widget("radio", "Practice mode").set_value("Individual questions").run()
        self.assertEqual(self.at.text_area[0].value, "single")
        self.evaluate.assert_called_once()

    def test_empty_mock_shows_starters_and_reviews_skipped_questions(self):
        self.start()
        starters = []
        for i in range(5):
            box = self.widget("text_area", "Your answer")
            self.assertEqual(box.value, "")
            self.assertNotIn(box.placeholder, self.at.code[0].value)
            starters.append(box.placeholder)
            self.click("Skip & finish" if i == 4 else "Skip question")
        self.assertEqual(len(set(starters)), 5)
        self.assertTrue(all(not r.answer for r in self.current().responses))
        for panel, starter in zip(self.at.expander, starters, strict=True):
            self.assertIn(starter, [item.value for item in panel.text])
            self.assertTrue(any(item.value.startswith("• ") for item in panel.text))
        self.evaluate.assert_not_called()

    def test_individual_starter_does_not_become_an_answer(self):
        self.click("Generate questions")
        box = self.widget("text_area", "Your answer")
        self.assertIn("For example", box.placeholder)
        self.write("I would check the output.")
        self.assertEqual(self.at.text_area[0].value, "I would check the output.")
        self.assertNotIn(box.placeholder, self.at.code[0].value)
        self.evaluate.assert_not_called()
