"""Regression tests for the resume matcher's session behaviour (Phase 3)."""
import unittest

from careerlens import ai
from careerlens.models import Analysis
from tests.app_case import AppCase, RESUME


class SessionFlowTests(AppCase):
    def nav(self):
        return next(m.value for m in self.at.sidebar.markdown if "<nav" in m.value)

    def test_guidance_and_locked_results(self):
        self.assertTrue(self.button("Analyze Match").disabled)
        self.assertIn("add your resume", self.captions())
        self.assertIn('class="locked"', self.nav())
        self.source("Paste text")
        self.resume_box().input("short").run()
        self.assertIn("more characters to the resume", self.captions())

    def test_results_survive_rerun_and_source_switch(self):
        self.fill()
        self.analyze_resume_match()
        self.assertTrue(self.results_shown())
        self.assertIn("Ready to review", self.nav())
        self.source("Upload PDF")
        self.assertFalse(self.results_shown())
        self.assertIn("Outdated", self.nav())
        self.source("Paste text")
        self.assertEqual(self.resume_box().value, RESUME)
        self.assertTrue(self.results_shown())
        self.assertEqual(len(self.gemini_calls), 1)

    def test_edit_invalidates_and_undo_restores(self):
        self.fill()
        self.analyze_resume_match()
        self.resume_box().input(RESUME + " changed").run()
        self.assertFalse(self.results_shown())
        self.resume_box().input(RESUME).run()
        self.assertTrue(self.results_shown())

    def test_saved_pdf_text_and_removal(self):
        self.at.session_state["pdf_text"] = RESUME
        self.at.session_state["pdf_name"] = "cv.pdf"
        self.at.session_state["pdf_hash"] = "x"
        self.at.run()
        self.assertTrue(any("earlier upload" in i.value for i in self.at.info))
        self.button("Remove this PDF").click().run()
        self.assertEqual(self.at.session_state["pdf_text"], "")

    def test_clear_session_keeps_cooldown(self):
        self.fill()
        self.analyze_resume_match()
        last_run = self.at.session_state["last_run"]
        self.button("Clear session").click().run()
        self.assertIsNone(self.at.session_state["analysis"])
        self.assertEqual(self.at.session_state["last_run"], last_run)
        self.assertEqual((self.at.radio[0].value, self.job_box().value, self.at.checkbox[0].value),
                         ("Upload PDF", "", False))
        self.source("Paste text")
        self.assertEqual(self.resume_box().value, "")

    def test_failure_keeps_inputs_and_empty_result_renders(self):
        self.gemini_result = ai.AnalysisError("Mock failure.")
        self.fill()
        self.analyze_resume_match()
        self.assertIn("still here", self.at.error[0].value)
        self.assertEqual(self.resume_box().value, RESUME)
        self.analyze_resume_match()
        self.assertTrue(any("Please wait" in w.value for w in self.at.warning))
        self.at.session_state["last_run"] = 0.0
        self.gemini_result = Analysis()
        self.analyze_resume_match()
        self.assertIn("No requirements were identified", self.markdown())


if __name__ == "__main__":
    unittest.main()
