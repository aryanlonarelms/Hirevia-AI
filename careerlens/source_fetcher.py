"""Choose which Python files may be read, and fetch them through GitHub's Git Blobs API."""
import base64
import binascii
import hashlib
import math
import re
from pathlib import PurePosixPath

from careerlens import github_client as gh
from careerlens.proof_models import RepoRef, SourceFile

MAX_FILES = 5
MAX_FILE_BYTES = 100 * 1000
MAX_TOTAL_BYTES = 500 * 1000
MAX_BLOB_RESPONSE = 200_000  # base64 of the file limit, plus metadata
REGULAR_MODES = {"100644", "100755"}

_DEPENDENCY_DIRS = {"venv", ".venv", "env", ".env", "envs", "virtualenv", "site-packages", "node_modules",
                    "vendor", "vendored", "third_party", "external", ".tox", ".nox", ".eggs", "__pycache__",
                    ".git"}
_GENERATED_DIRS = {"build", "dist", "generated", "migrations"}
_GENERATED_NAME = re.compile(r"(_pb2|_pb2_grpc|[._]generated)\.py$")
_SENSITIVE_WORDS = {"secret", "secrets", "credential", "credentials", "password", "passwords", "passwd",
                    "token", "tokens", "apikey", "apikeys"}
_SENSITIVE_PHRASES = ("api_key", "private_key", "local_settings", "service_account")


def exclusion_reason(file: SourceFile) -> str:
    """Why this file is never read, or an empty string if it is eligible."""
    path = PurePosixPath(file.path)
    if file.mode == "120000":
        return "Symbolic link"
    if file.mode not in REGULAR_MODES:
        return "Not a regular file"
    if path.suffix.lower() != ".py":
        return "Not a Python file"
    folders = {part.lower() for part in path.parts[:-1]}
    if folders & _DEPENDENCY_DIRS:
        return "Environment or dependency folder"
    if folders & _GENERATED_DIRS or _GENERATED_NAME.search(path.name.lower()):
        return "Generated file"
    lowered = [part.lower() for part in (*path.parts[:-1], path.stem)]
    if any(_SENSITIVE_WORDS.intersection(re.split(r"[_.\-]", part)) or any(p in part for p in _SENSITIVE_PHRASES)
           or part.startswith(".env") for part in lowered):
        return "May contain credentials"
    if file.size > MAX_FILE_BYTES:
        return "Larger than 100 KB"
    return ""


def eligible_files(files: list[SourceFile]) -> list[SourceFile]:
    return sorted((f for f in files if not exclusion_reason(f)), key=lambda f: f.path.lower())


def _is_test(path: PurePosixPath) -> bool:
    return (path.name.startswith("test_") or path.name.endswith("_test.py")
            or bool({"test", "tests"} & {p.lower() for p in path.parts[:-1]}))


def _priority(file: SourceFile) -> float:
    path = PurePosixPath(file.path)
    name, folders = path.stem.lower(), [p.lower() for p in path.parts[:-1]]
    score = math.log10(file.size + 1) - len(folders)  # some substance, close to the root
    score += 5 if name in {"app", "main", "__main__", "server", "api", "cli", "wsgi", "asgi", "streamlit_app"} else 0
    score += 2 if set(folders) & {"src", "app", "api", "core", "lib", "services"} else 0
    score -= 4 if set(folders) & {"docs", "examples", "example", "samples", "scripts", "benchmarks"} else 0
    score -= 5 if name in {"__init__", "setup", "conf", "conftest", "noxfile"} else 0
    return score


def suggest_files(files: list[SourceFile]) -> list[SourceFile]:
    """Up to five files: mostly application code, plus one test file when there is one."""
    ranked = sorted((f for f in eligible_files(files) if f.size > 0), key=lambda f: (-_priority(f), f.path))
    tests = [f for f in ranked if _is_test(PurePosixPath(f.path))]
    code = [f for f in ranked if f not in tests]
    chosen, total = [], 0
    for file in code[:MAX_FILES - bool(tests)] + tests[:1] + code[MAX_FILES - bool(tests):] + tests[1:]:
        if len(chosen) == MAX_FILES:
            break
        if total + file.size <= MAX_TOTAL_BYTES:
            chosen.append(file)
            total += file.size
    return chosen


def fetch_blob(ref: RepoRef, sha: str) -> bytes:
    """Download one blob and check it is exactly the content its identifier names."""
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha):
        raise gh.GitHubUnavailable("Invalid file identifier.")
    data = gh.get_json(f"/repos/{ref.owner}/{ref.name}/git/blobs/{sha}", MAX_BLOB_RESPONSE)
    try:
        if data["sha"] != sha or data["encoding"] != "base64":
            raise ValueError("Unexpected blob")
        if not isinstance(data["size"], int) or data["size"] < 0:
            raise ValueError("Invalid size")
        if data["size"] > MAX_FILE_BYTES:
            raise gh.ResponseTooLarge("This file is larger than 100 KB.")
        content = base64.b64decode("".join(data["content"].split()), validate=True)
    except (KeyError, TypeError, AttributeError, ValueError, binascii.Error) as error:
        raise gh.GitHubUnavailable("GitHub returned invalid file content.") from error
    algorithm = hashlib.sha1 if len(sha) == 40 else hashlib.sha256
    if len(content) != data["size"] or algorithm(b"blob %d\0" % len(content) + content).hexdigest() != sha:
        raise gh.GitHubUnavailable("The file content did not match its identifier.")
    return content
