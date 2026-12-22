"""Mocked GitHub responses. No test in this project touches the network."""
import io
import json
from email.message import Message
from urllib.error import HTTPError

SHA = "a" * 40
TREE_SHA = "b" * 40


def blob(path):
    return {"path": path, "type": "blob"}


def repo_payloads(**meta):
    """Path suffix -> payload for one healthy repository."""
    return {
        "": {"full_name": "Octo/Demo", "description": "A demo <script>alert(1)</script>", "language": "Python",
             "stargazers_count": 7, "forks_count": 2, "updated_at": "2026-05-01T10:00:00Z",
             "default_branch": "main", "fork": False, "archived": False, "private": False, **meta},
        "/languages": {"Python": 900, "HTML": 100},
        "/commits": [{"sha": SHA, "commit": {"committer": {"date": "2026-04-30T09:00:00Z"},
                                             "tree": {"sha": TREE_SHA}}}],
        "/git/trees": {"truncated": False, "tree": [
            {"path": "src", "type": "tree"}, {"path": "tests", "type": "tree"},
            blob("README.md"), blob("requirements.txt"), blob("src/app.py"), blob("tests/test_app.py"),
            blob(".github/workflows/ci.yml"), blob("node_modules/pkg/index.js")]},
    }


class Response(io.BytesIO):
    def __init__(self, body: bytes, url: str):
        super().__init__(body)
        self.url = url

    def geturl(self):
        return self.url


def http_error(status, headers=None, body=b"{}"):
    message = Message()
    for key, value in (headers or {}).items():
        message[key] = value
    return HTTPError("https://api.github.com/x", status, "error", message, io.BytesIO(body))


class FakeGitHub:
    """Stands in for github_client._open and records every request.

    A route value may be JSON data, raw bytes, or an exception to raise.
    """

    def __init__(self, routes=None):
        self.routes = repo_payloads() if routes is None else routes
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        path = request.full_url.split("?")[0].split("/repos/", 1)[1]
        parts = path.split("/", 2)
        suffix = "/" + parts[2] if len(parts) > 2 else ""
        if suffix.startswith("/git/trees"):
            suffix = "/git/trees"
        value = self.routes[suffix]
        if isinstance(value, BaseException):
            raise value
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        return Response(body, request.full_url)
