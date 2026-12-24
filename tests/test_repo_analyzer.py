import unittest
from unittest.mock import patch

from careerlens import github_client as gh
from careerlens.repo_analyzer import analyze_repository, clean, language_shares, summarize_tree
from tests.fakes import FakeGitHub, SHA, TREE_SHA, blob, http_error, repo_payloads

REF = gh.parse_repo_url("github.com/octo/demo")


def analyze(routes=None):
    fake = FakeGitHub(routes)
    with patch.object(gh, "_open", fake):
        return analyze_repository(REF), fake


class RepositoryTests(unittest.TestCase):
    def test_valid_repository(self):
        report, fake = analyze()
        self.assertEqual((report.full_name, report.primary_language, report.default_branch), ("Octo/Demo", "Python", "main"))
        self.assertEqual((report.stars, report.forks, report.latest_commit_sha), (7, 2, SHA))
        self.assertEqual([(x.name, round(x.percent)) for x in report.languages], [("Python", 90), ("HTML", 10)])
        tree = report.tree
        self.assertEqual((tree.total_files, tree.total_dirs, tree.source_files), (6, 2, 2))
        self.assertEqual(tree.readme, ["README.md"])
        self.assertEqual(tree.tests, ["tests/test_app.py"])
        self.assertEqual(tree.dependencies, ["requirements.txt"])
        self.assertEqual(tree.ci, [".github/workflows/ci.yml"])
        self.assertEqual(len(fake.requests), 4)
        self.assertIn(f"/git/trees/{TREE_SHA}", fake.requests[-1].full_url)
        self.assertTrue(all(r.full_url.startswith("https://api.github.com/repos/octo/demo") for r in fake.requests))

    def test_fork_and_archived(self):
        report, _ = analyze(repo_payloads(fork=True, archived=True, description=None, language=None))
        self.assertTrue(report.is_fork and report.is_archived)
        self.assertEqual((report.description, report.primary_language), ("", ""))

    def test_private_is_refused(self):
        with self.assertRaises(gh.RepoNotFound):
            analyze(repo_payloads(private=True))

    def test_invalid_repository(self):
        with self.assertRaises(gh.RepoNotFound):
            analyze({"": http_error(404)})

    def test_empty_repository(self):
        for commits in (http_error(409), []):
            with self.subTest(commits=commits):
                report, fake = analyze({**repo_payloads(language=None), "/commits": commits})
                self.assertTrue(report.is_empty)
                self.assertEqual((report.latest_commit_sha, report.tree.total_files), ("", 0))
                self.assertEqual(len(fake.requests), 2)

    def test_truncated_tree_is_disclosed(self):
        report, _ = analyze({**repo_payloads(), "/git/trees": {"truncated": True, "tree": [blob("a.py")]}})
        self.assertTrue(report.tree.truncated)
        self.assertFalse(report.tree.complete)

    def test_oversized_tree_keeps_other_facts(self):
        with patch.object(gh, "MAX_TREE_BYTES", 10):
            report, _ = analyze()
        self.assertFalse(report.tree.available)
        self.assertEqual(report.latest_commit_sha, SHA)

    def test_failure_midway_fails_the_analysis(self):
        with self.assertRaises(gh.RateLimited):
            analyze({**repo_payloads(), "/languages": http_error(403, {"x-ratelimit-remaining": "0"})})

    def test_malformed_payloads(self):
        for suffix, value in (("", []), ("", {"full_name": "a/b", "stargazers_count": -1}),
                              ("/commits", [{"sha": "../../evil"}]), ("/languages", {"Python": "many"}),
                              ("/git/trees", {"tree": [{"type": "blob"}]})):
            with self.subTest(suffix=suffix, value=value), self.assertRaises(gh.GitHubUnavailable):
                analyze({**repo_payloads(), suffix: value})


class ClassificationTests(unittest.TestCase):
    def test_test_detection(self):
        yes = ["test_a.py", "a_test.go", "src/b.test.tsx", "c.spec.js", "src/FooTest.java", "tests/helpers.py"]
        no = ["latest.py", "contest.js", "docs/spec/api.md", "tests/data.json", "Manifest.java"]
        self.assertEqual(set(summarize_tree([blob(p) for p in yes + no]).tests), set(yes))

    def test_readme_needs_exact_name_or_extension(self):
        yes = ["README", "readme.md", "ReadMe.rst", "docs/README.txt", ".github/Readme.MD"]
        no = ["readme_generator.py", "README-old.txt", "readmes.md", "READMEv2", "docs/readme_notes.md"]
        self.assertEqual(set(summarize_tree([blob(p) for p in yes + no]).readme), set(yes))

    def test_init_files_are_not_tests(self):
        paths = ["tests/__init__.py", "src/test/__INIT__.py", "tests/unit/__init__.py",
                 "tests/test_app.py", "tests/helpers.py"]
        tree = summarize_tree([blob(p) for p in paths])
        self.assertEqual(tree.tests, ["tests/test_app.py", "tests/helpers.py"])
        self.assertEqual(tree.source_files, 5)  # still source files

    def test_detected_counts_are_not_capped(self):
        tree = summarize_tree([blob(f"tests/test_{i}.py") for i in range(120)])
        self.assertEqual(len(tree.tests), 120)

    def test_vendored_files_do_not_count(self):
        tree = summarize_tree([blob("node_modules/x/package.json"), blob("vendor/a.go"), blob("main.go")])
        self.assertEqual((tree.total_files, tree.source_files, tree.dependencies), (3, 1, []))

    def test_clean_removes_controls_and_direction_overrides(self):
        self.assertEqual(clean("a\nb\t\x00c\u202ed"), "a b cd")
        self.assertEqual(clean(None), "")

    def test_no_languages(self):
        self.assertEqual(language_shares({}), [])


if __name__ == "__main__":
    unittest.main()
