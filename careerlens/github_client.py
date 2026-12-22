"""Minimal, unauthenticated, read-only client for the GitHub REST API.

Safety rules: the host is fixed, redirects are refused, every request has a time and
size limit, and no credential is ever read or sent.
"""
import json
import re
import time
from datetime import datetime, timezone
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from careerlens.proof_models import RepoRef

API_HOST = "api.github.com"
API_ROOT = f"https://{API_HOST}"
TIMEOUT_SECONDS = 10      # per socket operation
DEADLINE_SECONDS = 30     # per response body
MAX_METADATA_BYTES = 1_000_000
MAX_TREE_BYTES = 8_000_000
MAX_URL_CHARS = 200

_REPO_URL = re.compile(
    r"(?:https://)?(?:www\.)?github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]{1,104})/?",
    re.ASCII | re.IGNORECASE,
)


class GitHubError(Exception):
    """Base class. The message is safe to show to the user."""


class InvalidRepoURL(GitHubError):
    pass


class RepoNotFound(GitHubError):
    pass


class EmptyRepository(GitHubError):
    pass


class RateLimited(GitHubError):
    pass


class ResponseTooLarge(GitHubError):
    pass


class GitHubUnavailable(GitHubError):
    pass


def parse_repo_url(value: str) -> RepoRef:
    """Accept only https://github.com/<owner>/<repository>."""
    text = (value or "").strip()
    match = _REPO_URL.fullmatch(text) if len(text) <= MAX_URL_CHARS else None
    if match:
        owner, name = match.group(1).lower(), match.group(2).lower().removesuffix(".git")
        if 0 < len(name) <= 100 and name not in (".", ".."):
            return RepoRef(owner=owner, name=name)
    raise InvalidRepoURL("Enter a repository address like https://github.com/owner/repository, "
                         "without extra paths such as /tree/main.")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # urllib then raises HTTPError with the 3xx status


_opener = build_opener(_NoRedirect)


def _open(request: Request):
    """The single point of network access (tests replace it)."""
    return _opener.open(request, timeout=TIMEOUT_SECONDS)


def _read_limited(response, limit: int) -> bytes:
    read = getattr(response, "read1", response.read)
    body, deadline = bytearray(), time.monotonic() + DEADLINE_SECONDS
    while chunk := read(65536):
        body += chunk
        if len(body) > limit:
            raise ResponseTooLarge("GitHub returned more data than Proof Lab will process.")
        if time.monotonic() > deadline:
            raise GitHubUnavailable("GitHub took too long to respond. Please try again.")
    return bytes(body)


def _translate(error: HTTPError) -> GitHubError:
    status, headers = error.code, error.headers or {}
    if 300 <= status < 400:
        return GitHubUnavailable("GitHub redirected this request, usually because the repository was renamed "
                                 "or moved. Paste its current address.")
    if status in (403, 429):
        try:
            message = error.read(2000).decode("utf-8", "replace").lower()
        except (OSError, HTTPException, AttributeError, KeyError):
            message = ""
        if status == 429 or headers.get("x-ratelimit-remaining") == "0" or headers.get("retry-after") \
                or "rate limit" in message:
            return RateLimited(_rate_limit_message(headers))
        return RepoNotFound("GitHub is not allowing access to this repository.")
    if status in (404, 451):
        return RepoNotFound("Repository not found. It may be private, deleted or misspelled; "
                            "Proof Lab reads public repositories only.")
    if status == 409:
        return EmptyRepository("This repository has no commits yet.")
    return GitHubUnavailable(f"GitHub could not complete the request (HTTP {status}). Please try again.")


def _rate_limit_message(headers) -> str:
    base = "GitHub's limit for requests without a token has been reached."
    try:
        if headers.get("retry-after"):
            return f"{base} Try again in about {max(1, (int(headers['retry-after']) + 59) // 60)} minute(s)."
        reset = datetime.fromtimestamp(int(headers["x-ratelimit-reset"]), timezone.utc)
        return f"{base} Try again after {reset:%H:%M} UTC."
    except (KeyError, TypeError, ValueError, OverflowError, OSError):
        return f"{base} Please try again later."


def get_json(path: str, limit: int = MAX_METADATA_BYTES):
    """GET https://api.github.com<path>. `path` must be built from a validated RepoRef."""
    if not path.startswith("/repos/"):
        raise ValueError("Only repository endpoints are allowed.")
    request = Request(API_ROOT + quote(path, safe="/?=&"), headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Hirevia-ProofLab",
    })
    try:
        with _open(request) as response:
            final = urlsplit(response.geturl())
            if (final.scheme, final.netloc) != ("https", API_HOST):
                raise GitHubUnavailable("Unexpected redirect away from the GitHub API.")
            body = _read_limited(response, limit)
        return json.loads(body)
    except HTTPError as error:  # before URLError: it is a subclass
        raise _translate(error) from error
    except (URLError, OSError, HTTPException) as error:
        raise GitHubUnavailable("Could not reach GitHub. Check your connection and try again.") from error
    except (ValueError, RecursionError) as error:
        raise GitHubUnavailable("GitHub returned an unreadable response. Please try again.") from error
