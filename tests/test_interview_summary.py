"""Check score arithmetic, limited coverage, local coaching and the downloadable PDF."""
import unittest
from unittest.mock import patch

import pymupdf
from streamlit.testing.v1 import AppTest

from careerlens.answer_models import Evaluation
from careerlens.interview_dashboard import dashboard_html
from careerlens.interview_pdf import interview_pdf
from careerlens.interview_summary import summarize
from careerlens.question_bank import CATEGORIES
from tests.test_mock_interview import APP


def evaluation(a=9, b=9, c=10, d=7):
    return Evaluation(technical_accuracy=a, conceptual_understanding=b, clarity=c, completeness=d,
                      overall_feedback="private feedback", strengths=["secret strength"], missing_concepts=[],
                      technical_corrections=[], improved_answer="secret answer", follow_up_question="private prompt")


def session(*values):
    return summarize("Streamlit", "Intermediate", [
        (name, i < len(values), values[i] if i < len(values) else None)
        for i, name in enumerate(CATEGORIES)])


def extract(summary):
    with pymupdf.open(stream=interview_pdf(summary), filetype="pdf") as doc:
        assert len(doc) == 1
        return doc[0].get_text()


class SummaryTests(unittest.TestCase):
    def test_one_evaluated_four_skipped(self):
        card = session(evaluation())
        self.assertEqual((card.score, card.answered, card.evaluated), (88, 1, 1))
        self.assertEqual(card.coverage, "1 of 5 evaluated")
        self.assertEqual([turn.percent for turn in card.turns], [88, None, None, None, None])
        self.assertIn("Clarity", card.highlights[0][1])
        self.assertIn("completeness", card.highlights[1][0])
        self.assertIn("Q2", card.highlights[2][0])

    def test_saved_answers_have_no_weight(self):
        card = session(None, evaluation(), None)
        self.assertEqual((card.answered, card.evaluated, card.score), (3, 1, 88))
        self.assertEqual(card.turns[0].status, "Saved")
        self.assertIsNone(card.turns[0].percent)
        self.assertIn("Q2", card.highlights[1][0])

    def test_raw_marks_rounded_once(self):
        # 35/40 and 34/40 yield 86.25%, not 86.5% from the rounded percentages.
        card = session(evaluation(), evaluation(d=6))
        self.assertEqual(card.score, 86)
        self.assertEqual(dict(card.averages)["Completeness"], 6.5)
        self.assertIn("Q2", card.highlights[1][0])

    def test_no_score_and_true_zero_are_distinct(self):
        for card in (session(), session(None, None), session(*([None] * 5))):
            self.assertEqual((card.score, card.averages), (None, ()))
            self.assertIn("Unscored", extract(card))
            self.assertIn("<strong>Unscored</strong>", dashboard_html(card))
        zero = session(evaluation(0, 0, 0, 0))
        self.assertEqual(zero.score_text, "0%")
        self.assertEqual(zero.evaluated, 1)
        self.assertIn("0%", extract(zero))
        self.assertIn("<strong>0%</strong>", dashboard_html(zero))

    def test_full_coverage_and_ties(self):
        card = session(*([evaluation(10, 10, 10, 10)] * 5))
        self.assertEqual(card.score, 100)
        self.assertEqual(card.coverage, "5 of 5 evaluated")
        self.assertIn("Stretch goal", str(card.highlights))
        self.assertNotIn("Highest average", str(card.highlights))
        self.assertIn("100%", extract(card))

    def test_ignore_feedback_on_blank_turn(self):
        card = summarize("Python", "Advanced", [("Debugging", False, evaluation())])
        self.assertIsNone(card.score)
        self.assertEqual(card.turns[0].status, "Skipped")

    def test_pdf_matches_dashboard_and_omits_free_text(self):
        card = session(evaluation(), None)
        pdf, html = extract(card), dashboard_html(card)
        for surface in (pdf, html):
            for phrase in ("88%", "1 of 5 evaluated", "Clarity", "Practise completeness"):
                self.assertIn(phrase, surface)
            for private in ("private feedback", "secret strength", "secret answer", "private prompt"):
                self.assertNotIn(private, surface)
        for category in CATEGORIES:
            self.assertIn(category, pdf)
        self.assertIn("Saved", pdf)
        self.assertIn("Skipped", pdf)

    def test_escaping_in_tips(self):
        card = summarize("Python", "Beginner", [("<b>unsafe</b>", False, None)])
        self.assertIn("&lt;b&gt;unsafe", dashboard_html(card))
        self.assertNotIn("<b>unsafe", dashboard_html(card))

    def test_finish_review_and_download_without_extra_evaluation(self):
        with patch("careerlens.answer_ui.evaluate_answer", return_value=evaluation()) as ai:
            at = AppTest.from_string(APP, default_timeout=15).run()

            def click(label):
                next(button for button in at.button if button.label == label).click().run()
                self.assertFalse(at.exception)

            at.toggle[0].set_value(True).run()
            next(r for r in at.radio if r.label == "Practice mode").set_value("Mock interview").run()
            click("Start mock interview")
            at.text_area[0].input("my confidential answer").run()
            at.checkbox[0].check().run()
            click("Evaluate my answer")
            click("Save & next")
            for _ in range(3):
                click("Skip question")
            self.assertFalse(at.get("download_button"))
            click("Skip & finish")
            self.assertEqual(len(at.get("download_button")), 1)
            at.run()
            ai.assert_called_once()
            click("Clear mock & start over")
            self.assertFalse(at.get("download_button"))
