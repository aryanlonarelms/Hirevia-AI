import unittest
from unittest.mock import patch

from careerlens import code_analyzer, github_client as gh
from careerlens.claim_models import ClaimStatus, Verification
from careerlens.claim_verification import EXAMPLES, verify
from careerlens.evidence_models import FileAnalysis
from careerlens.evidence_rules import TECHNOLOGIES
from careerlens.repo_analyzer import analyze_repository
from careerlens.resume_skills import extract_skills
from careerlens.source_fetcher import fetch_blob
from careerlens.source_intelligence import analyze_selected
from tests.fakes import SHA, FakeGitHub, git_sha, http_error, source_routes

FILES = {"app.py": b"import pandas as pd\nimport numpy\nimport requests\npd.read_csv('x')\nrequests.get('u')\n",
         "chart.py": b"import plotly.express as px\npx.bar([1])\n",
         "plotly.py": b"x = 1\n",  # a local module that shadows the library
         "bad.py": b"def (:\n"}
RESUME = "Skills: Pandas, NumPy, Django, Plotly, Docker, REST APIs, SQL. I have no experience with Flask."


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub(source_routes(FILES))
        patcher = patch.object(gh, "_open", self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.report = analyze_repository(gh.parse_repo_url("github.com/octo/demo"))

    def analyze(self, *paths):
        def load(ref, file):
            return FileAnalysis.model_validate(code_analyzer.analyze_source(fetch_blob(ref, file.sha)))
        return analyze_selected(self.report, list(paths), load)

    def verify(self, *paths, resume=RESUME) -> tuple[Verification, dict]:
        result = verify(extract_skills(resume), self.analyze(*paths))
        return result, {c.skill.key: c for c in result.claims}

    def test_all_five_categories(self):
        result, claims = self.verify("app.py", "chart.py", "plotly.py")
        self.assertEqual({key: c.status for key, c in claims.items()}, {
            "pandas": ClaimStatus.IMPLEMENTATION, "numpy": ClaimStatus.IMPORT_ONLY, "django": ClaimStatus.NONE,
            "plotly": ClaimStatus.UNABLE, "docker": ClaimStatus.OUTSIDE, "rest-api": ClaimStatus.OUTSIDE,
            "sql": ClaimStatus.OUTSIDE})
        self.assertEqual([result.count(s) for s in ClaimStatus], [1, 1, 1, 1, 3])
        order = list(ClaimStatus)
        self.assertEqual([order.index(c.status) for c in result.claims],
                         sorted(order.index(c.status) for c in result.claims))

    def test_source_links_are_pinned_to_the_commit_and_line(self):
        call = self.verify("app.py")[1]["pandas"].findings[0]
        self.assertEqual(call.url, f"https://github.com/octo/demo/blob/{SHA}/app.py#L4")

    def test_unsupported_is_different_from_no_evidence(self):
        claims = self.verify("app.py")[1]
        self.assertIn("says nothing either way", claims["docker"].explanation)
        self.assertIn("None of the analyzed files", claims["django"].explanation)
        self.assertIn("RESTful", claims["rest-api"].explanation)
        self.assertIn("SQL queries", claims["sql"].explanation)
        self.assertEqual(claims["docker"].findings, [])

    def test_shadowed_module_is_explained(self):
        self.assertIn("own module named plotly", self.verify("chart.py")[1]["plotly"].explanation)

    def test_partial_analysis_is_stated(self):
        claims = self.verify("app.py", "bad.py")[1]
        for key in ("numpy", "django"):
            self.assertIn("1 selected file(s) could not be analyzed", claims[key].explanation)
        self.assertNotIn("could not be analyzed", claims["pandas"].explanation)

    def test_failed_analysis_claims_nothing(self):
        for paths, routes in ((["bad.py"], {}), (["app.py"], {git_sha(FILES["app.py"]): http_error(500)})):
            with self.subTest(paths=paths):
                self.fake.routes["/git/blobs"].update(routes)
                result, claims = self.verify(*paths)
                for key in ("pandas", "numpy", "django", "plotly"):
                    self.assertEqual(claims[key].status, ClaimStatus.UNABLE)
                    self.assertIn("nothing is known", claims[key].explanation)
                self.assertEqual(claims["docker"].status, ClaimStatus.OUTSIDE)
                self.assertEqual(result.unclaimed, [])

    def test_code_technologies_missing_from_the_resume(self):
        unclaimed = {t.id for t in self.verify("app.py")[0].unclaimed}
        self.assertEqual(unclaimed, {"python", "http"})

    def test_a_negated_skill_found_in_code_is_listed_as_not_claimed(self):
        unclaimed = self.verify("app.py", resume="I have no experience with Pandas.")[0].unclaimed
        self.assertIn("pandas", {t.id for t in unclaimed})

    def test_no_scores_and_no_judgements(self):
        result = self.verify("app.py", "chart.py", "bad.py")[0]
        text = " ".join(c.explanation + " " + c.next_step for c in result.claims).lower()
        for word in ("%", "score", "confidence", "credib", "fraud", "verified", "proven", "proficien", "expert",
                     "honest", "authored", "lie"):
            self.assertNotRegex(text, rf"(?<![a-z]){word}" if word != "%" else "%")
        self.assertEqual(set(Verification.model_fields), {"claims", "unclaimed"})

    def test_every_claim_has_a_next_step(self):
        self.assertEqual({t.id for t in TECHNOLOGIES} - set(EXAMPLES), set())
        for claim in self.verify("app.py", "chart.py")[0].claims:
            self.assertGreater(len(claim.next_step), 20)


if __name__ == "__main__":
    unittest.main()
