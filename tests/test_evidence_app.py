import unittest

from tests.app_case import AppCase
from tests.fakes import git_sha, http_error, source_routes

SECRET = "sk-test-DO-NOT-SHOW"
FILES = {"app.py": f"import pandas as pd\nKEY = '{SECRET}'\npd.read_csv(KEY)\n".encode(),
         "helper.py": b"import numpy\n"}


class EvidenceAppTests(AppCase):
    def setUp(self):
        super().setUp()
        self.github.routes = source_routes(FILES)
        self.analyze_repo()

    def analyze_source(self):
        self.button("Analyze Source Code").click().run()
        self.assertFalse(self.at.exception)

    def blob_requests(self):
        return sum("/git/blobs/" in r.full_url for r in self.github.requests)

    def test_nothing_is_downloaded_until_requested(self):
        self.assertEqual(self.blob_requests(), 0)
        self.assertEqual(set(self.at.multiselect[0].value), {"app.py", "helper.py"})

    def test_evidence_shown_without_source_text(self):
        self.analyze_source()
        page = self.html()
        self.assertIn("pandas.read_csv()", page)
        self.assertIn("View source", page)
        self.assertNotIn(SECRET, page + self.markdown() + self.captions())
        self.assertNotIn(SECRET, repr(self.at.session_state["source_result"]))
        self.assertEqual(self.gemini_calls, [])

    def test_filter(self):
        self.analyze_source()
        self.at.radio(key="evidence_filter_0").set_value("Import only").run()
        self.assertIn("NumPy", self.html())
        self.assertNotIn("pandas.read_csv()", self.html())

    def test_results_are_cached(self):
        self.analyze_source()
        self.analyze_source()
        self.assertEqual(self.blob_requests(), 2)

    def test_changing_selection_is_flagged(self):
        self.analyze_source()
        self.at.multiselect[0].set_value(["app.py"]).run()
        self.assertTrue(any("selection changed" in i.value for i in self.at.info))
        self.at.multiselect[0].set_value([]).run()
        self.assertTrue(self.button("Analyze Source Code").disabled)

    def technical_panels(self):
        return [e for e in self.at.expander if "technical details" in e.label]

    def filters(self):
        return [r for r in self.at.radio if r.key.startswith("evidence_filter")]

    def test_changed_selection_hides_all_old_evidence(self):
        self.analyze_source()
        self.assertEqual(len(self.at.get("plotly_chart")), 2)  # languages and evidence
        for changed in (["app.py"], []):
            with self.subTest(changed=changed):
                self.at.multiselect[0].set_value(changed).run()
                self.assertTrue(any("selection changed" in i.value for i in self.at.info))
                for marker in ("pl-tech", "pl-counters", "pl-source", "pl-findings", "pl-absent", "pandas.read_csv()"):
                    self.assertNotIn(marker, self.html())
                self.assertEqual(len(self.at.get("plotly_chart")), 1)
                self.assertEqual((self.technical_panels(), self.filters()), ([], []))

    def test_restoring_the_selection_needs_no_new_requests(self):
        self.analyze_source()
        requests = len(self.github.requests)
        self.at.multiselect[0].set_value(["app.py"]).run()
        self.at.multiselect[0].set_value(["helper.py", "app.py"]).run()  # same files, different order
        self.assertFalse(any("selection changed" in i.value for i in self.at.info))
        self.assertIn("pl-tech", self.html())
        self.assertIn("pandas.read_csv()", self.html())
        self.assertEqual(len(self.at.get("plotly_chart")), 2)
        self.assertTrue(self.technical_panels())
        self.assertEqual(len(self.github.requests), requests)

    def test_switching_repository_clears_evidence(self):
        self.analyze_source()
        self.github.routes = source_routes({"main.py": b"x = 1\n"}, full_name="Octo/Other")
        self.analyze_repo("github.com/octo/other")
        self.assertIsNone(self.at.session_state["source_result"])
        self.assertEqual(self.at.multiselect[0].value, ["main.py"])
        self.assertNotIn("pandas.read_csv()", self.html())

    def test_clear_session(self):
        self.analyze_source()
        self.button("Clear session").click().run()
        self.assertIsNone(self.at.session_state["source_result"])
        self.assertEqual(len(self.at.multiselect), 0)

    def test_rate_limit_shows_partial_result_and_is_not_cached(self):
        sha = git_sha(FILES["helper.py"])
        payload = self.github.routes["/git/blobs"][sha]
        self.github.routes["/git/blobs"][sha] = http_error(429, {"retry-after": "60"})
        self.analyze_source()
        self.assertTrue(any("Partial analysis" in w.value for w in self.at.warning))
        self.github.routes["/git/blobs"][sha] = payload
        self.analyze_source()
        self.assertEqual(self.at.session_state["source_result"].analyzed_count, 2)

    def test_resume_match_is_unaffected(self):
        self.analyze_source()
        self.fill()
        self.analyze_resume_match()
        self.assertTrue(self.results_shown())
        self.assertIsNotNone(self.at.session_state["source_result"])


if __name__ == "__main__":
    unittest.main()
