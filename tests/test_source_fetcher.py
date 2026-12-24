import base64
import unittest
from unittest.mock import patch

from careerlens import github_client as gh
from careerlens import source_fetcher as sf
from careerlens.proof_models import SourceFile
from tests.fakes import FakeGitHub, blob_payload, git_sha, http_error

REF = gh.parse_repo_url("github.com/octo/demo")


def file(path, size=100, mode="100644"):
    return SourceFile(path=path, sha="c" * 40, size=size, mode=mode)


class SelectionTests(unittest.TestCase):
    def test_exclusions(self):
        excluded = ["venv/a.py", ".venv/lib/a.py", "x/site-packages/a.py", "vendor/a.py", "third_party/a.py",
                    "node_modules/a.py", "build/a.py", "app/migrations/0001.py", "api_pb2.py", "secrets.py",
                    "config/credentials.py", "app/my_password.py", "api_keys/a.py", "secrets/loader.py",
                    "auth_token.py", "local_settings.py", ".env.d/a.py", "README.md"]
        for path in excluded:
            with self.subTest(path=path):
                self.assertTrue(sf.exclusion_reason(file(path)))
        for path in ("app.py", "src/tokenizer.py", "tests/test_app.py", "my pkg/main.py"):
            with self.subTest(path=path):
                self.assertEqual(sf.exclusion_reason(file(path)), "")

    def test_links_modes_and_size(self):
        self.assertEqual(sf.exclusion_reason(file("a.py", mode="120000")), "Symbolic link")
        self.assertEqual(sf.exclusion_reason(file("a.py", mode="160000")), "Not a regular file")
        self.assertEqual(sf.exclusion_reason(file("a.py", size=sf.MAX_FILE_BYTES)), "")
        self.assertEqual(sf.exclusion_reason(file("a.py", size=sf.MAX_FILE_BYTES + 1)), "Larger than 100 KB")

    def test_suggestions(self):
        files = [file(p) for p in ("zz/deep/nested/util.py", "docs/conf.py", "app.py", "src/core.py", "setup.py",
                                   "pkg/__init__.py", "main.py", "tests/test_core.py", "secrets.py", "other.py")]
        chosen = [f.path for f in sf.suggest_files(files)]
        self.assertEqual(len(chosen), sf.MAX_FILES)
        self.assertEqual(set(chosen[:2]), {"app.py", "main.py"})
        self.assertIn("tests/test_core.py", chosen)
        self.assertNotIn("secrets.py", chosen)

    def test_suggestions_respect_total_size(self):
        chosen = sf.suggest_files([file(f"m{i}.py", size=99_000) for i in range(9)])
        self.assertLessEqual(len(chosen), sf.MAX_FILES)
        self.assertLessEqual(sum(f.size for f in chosen), sf.MAX_TOTAL_BYTES)


class BlobTests(unittest.TestCase):
    content = b"import os\n"

    def fetch(self, payload, sha=None):
        sha = sha or git_sha(self.content)
        fake = FakeGitHub({"/git/blobs": {sha: payload}})
        with patch.object(gh, "_open", fake):
            return sf.fetch_blob(REF, sha), fake

    def test_valid_blob_from_official_endpoint(self):
        content, fake = self.fetch(blob_payload(self.content))
        self.assertEqual(content, self.content)
        self.assertEqual(fake.requests[0].full_url,
                         f"https://api.github.com/repos/octo/demo/git/blobs/{git_sha(self.content)}")

    def test_invalid_responses(self):
        good = blob_payload(self.content)
        cases = [{}, [], {**good, "sha": "d" * 40}, {**good, "encoding": "utf-8"}, {**good, "content": "@@@"},
                 {**good, "size": 3}, {**good, "size": "10"}, {**good, "content": None},
                 {**good, "content": base64.b64encode(b"tampered!!").decode()}]
        for payload in cases:
            with self.subTest(payload=str(payload)[:60]), self.assertRaises(gh.GitHubUnavailable):
                self.fetch(payload)

    def test_oversized(self):
        big = b"#" * (sf.MAX_FILE_BYTES + 1)
        with self.assertRaises(gh.ResponseTooLarge):
            self.fetch(blob_payload(big), git_sha(big))
        with self.assertRaises(gh.ResponseTooLarge):
            self.fetch(b"x" * (sf.MAX_BLOB_RESPONSE + 1))

    def test_bad_identifier_makes_no_request(self):
        with patch.object(gh, "_open") as opened, self.assertRaises(gh.GitHubUnavailable):
            sf.fetch_blob(REF, "../../secrets")
        opened.assert_not_called()

    def test_rate_limit_and_private(self):
        with self.assertRaises(gh.RateLimited):
            self.fetch(http_error(403, {"x-ratelimit-remaining": "0"}))
        with self.assertRaises(gh.RepoNotFound):
            self.fetch(http_error(404))


if __name__ == "__main__":
    unittest.main()
