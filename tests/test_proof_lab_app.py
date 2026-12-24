import unittest
from unittest.mock import patch

from careerlens import proof_ui
from tests.app_case import AppCase
from tests.fakes import http_error, repo_payloads


class ProofLabTests(AppCase):
    def test_empty_state_needs_no_resume(self):
        self.assertIn("No repository analyzed yet", self.html())
        self.assertFalse(self.button("Analyze Repository").disabled)
        self.assertEqual(self.github.requests, [])

    def test_success_escapes_external_text(self):
        self.analyze_repo()
        page = self.html()
        self.assertIn("Octo/Demo", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>", page)
        self.assertEqual(page.count("pl-signal is-found"), 4)
        self.assertEqual(self.gemini_calls, [])

    def test_invalid_url_makes_no_request(self):
        self.analyze_repo("https://evil.test/octo/demo")
        self.assertIn("Enter a repository address", self.at.error[0].value)
        self.assertEqual(self.github.requests, [])

    def test_failure_replaces_old_report(self):
        self.analyze_repo()
        self.github.routes = {"": http_error(403, {"x-ratelimit-remaining": "0"})}
        self.analyze_repo("github.com/octo/other")
        self.assertIn("limit", self.at.error[0].value)
        self.assertNotIn("Octo/Demo", self.html())

    def test_truncated_tree_shows_unknown_not_absent(self):
        self.github.routes = {**repo_payloads(), "/git/trees": {"truncated": True, "tree": []}}
        self.analyze_repo()
        self.assertTrue(any("truncated" in w.value for w in self.at.warning))
        self.assertEqual(self.html().count("pl-signal is-unknown"), 4)

    def test_empty_repository(self):
        self.github.routes = {**repo_payloads(), "/commits": http_error(409)}
        self.analyze_repo()
        self.assertTrue(any("no commits" in i.value for i in self.at.info))

    def test_results_are_cached(self):
        self.analyze_repo()
        self.analyze_repo("github.com/OCTO/DEMO.git")
        self.assertEqual(len(self.github.requests), 4)
        self.assertEqual(proof_ui.CACHE_SECONDS, 600)

    def test_errors_are_not_cached(self):
        self.github.routes = {"": http_error(500)}
        self.analyze_repo()
        self.github.routes = repo_payloads()
        self.analyze_repo()
        self.assertIn("Octo/Demo", self.html())

    def test_unexpected_error_is_contained(self):
        with patch.object(proof_ui, "analyze_repository", side_effect=RuntimeError("internal detail")):
            self.analyze_repo()
        self.assertNotIn("internal detail", self.at.error[0].value)

    def test_clear_session(self):
        self.analyze_repo()
        self.button("Clear session").click().run()
        self.assertEqual(self.at.text_input[0].value, "")
        self.assertIsNone(self.at.session_state["proof_report"])
        self.assertIn("No repository analyzed yet", self.html())

    def test_resume_match_and_proof_lab_are_independent(self):
        self.fill()
        self.analyze_resume_match()
        self.analyze_repo()
        self.assertTrue(self.results_shown())
        self.assertIn("Python developer", self.resume_box().value)
        self.assertIn("Octo/Demo", self.html())
        self.assertEqual(len(self.gemini_calls), 1)


if __name__ == "__main__":
    unittest.main()
