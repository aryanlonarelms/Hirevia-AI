import unittest
from unittest.mock import patch

from careerlens import code_analyzer, github_client as gh
from careerlens.evidence_models import Category, FileAnalysis
from careerlens.repo_analyzer import analyze_repository
from careerlens.source_fetcher import fetch_blob
from careerlens.source_intelligence import analyze_selected
from tests.fakes import SHA, FakeGitHub, git_sha, http_error, source_routes

REF = gh.parse_repo_url("github.com/octo/demo")
FILES = {"app.py": b"import pandas as pd\nimport numpy\npd.read_csv('x')\n",
         "my dir/a#b?.py": b"import streamlit as st\nst.write(1)\n",
         "bad.py": b"def (:\n"}


class IntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub(source_routes(FILES))
        patcher = patch.object(gh, "_open", self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.report = analyze_repository(REF)

    def run_analysis(self, paths, report=None):
        def load(ref, file):
            return FileAnalysis.model_validate(code_analyzer.analyze_source(fetch_blob(ref, file.sha)))
        self.progress = []
        return analyze_selected(report or self.report, paths, load, lambda *step: self.progress.append(step))

    def tech(self, result, tech_id):
        return next(t for t in result.technologies if t.id == tech_id)

    def test_tree_keeps_original_identifiers(self):
        kept = {f.path: (f.sha, f.size, f.mode) for f in self.report.tree.python_files}
        self.assertEqual(kept["my dir/a#b?.py"], (git_sha(FILES["my dir/a#b?.py"]), len(FILES["my dir/a#b?.py"]), "100644"))

    def test_categories_links_and_lines(self):
        result = self.run_analysis(["app.py", "my dir/a#b?.py"])
        self.assertEqual(self.tech(result, "pandas").category, Category.IMPLEMENTATION)
        self.assertEqual(self.tech(result, "numpy").category, Category.IMPORT_ONLY)
        self.assertEqual(self.tech(result, "django").category, Category.NONE)
        call = next(f for f in self.tech(result, "pandas").findings if f.category is Category.IMPLEMENTATION)
        self.assertEqual((call.path, call.line, call.rule_id), ("app.py", 3, "PANDAS.CALL"))
        self.assertEqual(call.url, f"https://github.com/octo/demo/blob/{SHA}/app.py#L3")
        self.assertEqual(self.tech(result, "streamlit").findings[0].url,
                         f"https://github.com/octo/demo/blob/{SHA}/my%20dir/a%23b%3F.py#L2")
        self.assertEqual(self.progress, [(1, 2), (2, 2)])

    def test_http_requests_are_named_honestly(self):
        self.fake.routes = source_routes({"built.py": b"import requests\ns = requests.Session()\n",
                                          "sent.py": b"import httpx\nwith httpx.Client() as c:\n    c.get('u')\n",
                                          "typed.py": b"import requests\ns: requests.Session = {}\ns.get('n')\n"})
        report = analyze_repository(REF)
        for path in ("built.py", "typed.py"):
            only_imported = self.tech(self.run_analysis([path], report), "http")
            self.assertEqual((only_imported.name, only_imported.category), ("HTTP requests", Category.IMPORT_ONLY))
        sent = self.tech(self.run_analysis(["sent.py"], report), "http")
        self.assertEqual(sent.category, Category.IMPLEMENTATION)
        self.assertEqual([f.rule_id for f in sent.findings], ["HTTP.CALL", "HTTP.IMPORT"])
        wording = " ".join(f.explanation for f in sent.findings)
        self.assertNotIn("REST", wording)
        self.assertNotIn("imports HTTP requests", wording)

    def test_python_import_only(self):
        self.fake.routes = source_routes({"a.py": b"import os\n", "b.py": b"def f(): pass\n"})
        report = analyze_repository(REF)
        self.assertEqual(self.tech(self.run_analysis(["a.py"], report), "python").category, Category.IMPORT_ONLY)
        both = self.tech(self.run_analysis(["a.py", "b.py"], report), "python")
        self.assertEqual({f.category for f in both.findings}, {Category.IMPLEMENTATION})

    def test_partial_analysis_reports_reasons(self):
        result = self.run_analysis(["app.py", "bad.py"])
        self.assertEqual((result.analyzed_count, result.skipped_count), (1, 1))
        self.assertIn("Not valid Python", result.files[1].reason)

    def test_nothing_analyzable(self):
        result = self.run_analysis(["bad.py"])
        self.assertTrue(all(t.category is Category.UNABLE for t in result.technologies))

    def test_rate_limit_stops_and_keeps_earlier_results(self):
        self.fake.routes["/git/blobs"][git_sha(FILES["my dir/a#b?.py"])] = http_error(403, {"x-ratelimit-remaining": "0"})
        before = len(self.fake.requests)
        result = self.run_analysis(["app.py", "my dir/a#b?.py", "bad.py"])
        self.assertEqual(result.analyzed_count, 1)
        self.assertIn("limit", result.stopped_early)
        self.assertEqual(len(self.fake.requests) - before, 2)

    def test_selection_is_validated(self):
        six = {f"m{i}.py": b"x = %d\n" % i for i in range(6)}
        self.fake.routes = source_routes({**six, "secrets.py": b"k = 1\n"})
        report = analyze_repository(REF)
        for paths in ([], list(six), ["m0.py", "m0.py"], ["secrets.py"], ["../etc.py"]):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                self.run_analysis(paths, report)

    def test_local_module_is_not_mistaken_for_the_library(self):
        self.fake.routes = source_routes({"flask.py": b"x = 1\n", "app.py": b"import flask\nflask.Flask(1)\n"})
        flask = self.tech(self.run_analysis(["app.py"], analyze_repository(REF)), "flask")
        self.assertEqual((flask.category, flask.findings), (Category.UNABLE, []))
        self.assertIn("own module", flask.note)


if __name__ == "__main__":
    unittest.main()
