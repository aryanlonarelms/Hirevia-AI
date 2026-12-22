import unittest
from unittest.mock import patch
from urllib.error import URLError

from careerlens import github_client as gh
from tests.fakes import FakeGitHub, Response, http_error


class UrlValidationTests(unittest.TestCase):
    def test_accepted_forms(self):
        for url in ("https://github.com/Octo/Demo", "github.com/octo/demo/", "https://www.github.com/octo/demo.git",
                    "  https://GitHub.com/OCTO/DEMO  "):
            with self.subTest(url=url):
                ref = gh.parse_repo_url(url)
                self.assertEqual((ref.owner, ref.name), ("octo", "demo"))
        self.assertEqual(gh.parse_repo_url("github.com/a-b/.github").name, ".github")

    def test_rejected(self):
        bad = ["", None, "octo/demo", "http://github.com/o/r", "https://gitlab.com/o/r",
               "https://github.com.evil.test/o/r", "https://evil.test/github.com/o/r",
               "https://github.com@evil.test/o/r", "https://user:pw@github.com/o/r", "https://github.com:8443/o/r",
               "https://api.github.com/repos/o/r", "https://github.com/o", "https://github.com/o/r/tree/main",
               "https://github.com/o/r?x=1", "https://github.com/o/r#x", "https://github.com/o/..",
               "https://github.com/o/.", "https://github.com/o/.git", "https://github.com/-o/r",
               "https://github.com/o/r%2F..", "https://github.com/o/r\nhttps://evil.test",
               "https://github.com/o\\r", "https://github.com/\u212a/r", "https://github.com/o/" + "a" * 300,
               "file:///etc/passwd", "http://127.0.0.1/o/r"]
        for url in bad:
            with self.subTest(url=url), self.assertRaises(gh.InvalidRepoURL):
                gh.parse_repo_url(url)


class RequestTests(unittest.TestCase):
    def call(self, value, limit=gh.MAX_METADATA_BYTES):
        fake = FakeGitHub({"": value})
        with patch.object(gh, "_open", fake):
            return fake, gh.get_json("/repos/o/r", limit)

    def assert_error(self, value, kind, text=""):
        with self.assertRaises(kind) as caught:
            self.call(value)
        self.assertIn(text, str(caught.exception))

    def test_fixed_host_and_no_credentials(self):
        fake, data = self.call({"ok": 1})
        request = fake.requests[0]
        self.assertEqual(data, {"ok": 1})
        self.assertEqual(request.full_url, "https://api.github.com/repos/o/r")
        self.assertEqual(request.get_method(), "GET")
        self.assertNotIn("Authorization", dict(request.header_items()))

    def test_only_repository_paths(self):
        with self.assertRaises(ValueError):
            gh.get_json("@evil.test/x")

    def test_timeout_is_passed_to_transport(self):
        with patch.object(gh._opener, "open") as opened:
            gh._open("request")
        opened.assert_called_once_with("request", timeout=gh.TIMEOUT_SECONDS)

    def test_redirects_refused(self):
        self.assertIsNone(gh._NoRedirect().redirect_request(None, None, 301, "", {}, "https://evil.test"))
        self.assert_error(http_error(301, {"Location": "https://evil.test"}), gh.GitHubUnavailable, "redirected")
        with patch.object(gh, "_open", lambda request: Response(b"{}", "https://evil.test/repos/o/r")), \
                self.assertRaises(gh.GitHubUnavailable):
            gh.get_json("/repos/o/r")

    def test_http_failures(self):
        self.assert_error(http_error(404), gh.RepoNotFound, "private")
        self.assert_error(http_error(451), gh.RepoNotFound)
        self.assert_error(http_error(403), gh.RepoNotFound, "not allowing")
        self.assert_error(http_error(409), gh.EmptyRepository)
        self.assert_error(http_error(500), gh.GitHubUnavailable, "500")

    def test_rate_limits(self):
        self.assert_error(http_error(403, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": "3600"}),
                          gh.RateLimited, "01:00 UTC")
        self.assert_error(http_error(429, {"retry-after": "120"}), gh.RateLimited, "2 minute")
        self.assert_error(http_error(403, body=b'{"message":"secondary rate limit"}'), gh.RateLimited, "later")

    def test_retry_after_rounds_up_to_minutes(self):
        for seconds, minutes in ((1, 1), (60, 1), (61, 2), (90, 2), (119, 2), (120, 2), (121, 3)):
            with self.subTest(seconds=seconds):
                self.assert_error(http_error(429, {"retry-after": str(seconds)}), gh.RateLimited,
                                  f"about {minutes} minute(s)")

    def test_network_failures(self):
        for failure in (URLError("down"), TimeoutError(), ConnectionResetError()):
            with self.subTest(failure=failure):
                self.assert_error(failure, gh.GitHubUnavailable, "Could not reach")

    def test_bad_and_oversized_bodies(self):
        self.assert_error(b"<html>", gh.GitHubUnavailable, "unreadable")
        with self.assertRaises(gh.ResponseTooLarge):
            self.call(b"x" * 101, limit=100)

    def test_slow_body_hits_deadline(self):
        with patch.object(gh.time, "monotonic", side_effect=[0, gh.DEADLINE_SECONDS + 1]):
            self.assert_error({"a": 1}, gh.GitHubUnavailable, "too long")


if __name__ == "__main__":
    unittest.main()
