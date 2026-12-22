"""Turn GitHub API responses into a RepoReport. Pure logic: no Streamlit, no code execution."""
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import PurePosixPath

from careerlens import github_client as gh
from careerlens.proof_models import LanguageShare, RepoRef, RepoReport, SourceFile, TreeSummary

MAX_LISTED_FILES = 2000
MAX_PYTHON_FILES = 3000
MAX_PATH_CHARS = 400

SOURCE_SUFFIXES = frozenset(
    ".py .ipynb .js .jsx .mjs .cjs .ts .tsx .vue .svelte .html .css .scss .java .kt .scala .c .h .cpp .cc .cxx "
    ".hpp .cs .go .rs .rb .php .swift .m .mm .r .jl .dart .lua .pl .sh .bash .ps1 .sql .ex .exs .clj .hs .sol".split())
IGNORED_DIRS = frozenset({"node_modules", "vendor", "third_party", "dist", "build", ".venv", "venv",
                          "__pycache__", "site-packages"})
DEPENDENCY_FILES = frozenset({"pyproject.toml", "setup.py", "setup.cfg", "pipfile", "environment.yml",
                              "package.json", "pom.xml", "build.gradle", "build.gradle.kts", "go.mod",
                              "cargo.toml", "gemfile", "composer.json", "pubspec.yaml"})
CI_FILES = frozenset({".gitlab-ci.yml", ".circleci/config.yml", "jenkinsfile", "azure-pipelines.yml",
                      ".travis.yml", "bitbucket-pipelines.yml"})
TEST_DIRS = frozenset({"test", "tests", "__tests__", "spec"})
_TEST_NAME = re.compile(r"(^test_.+\.py$)|(_test\.(py|go|rb|dart)$)|(\.(test|spec)\.[cm]?[jt]sx?$)|(_spec\.rb$)")
_JVM_TEST_NAME = re.compile(r"Tests?\.(java|kt|cs)$")
_SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def clean(value, limit: int = 300) -> str:
    """One line of external text, without control or direction-override characters."""
    if not isinstance(value, str):
        return ""
    visible = "".join(" " if c.isspace() else c for c in value if c.isspace() or unicodedata.category(c)[0] != "C")
    return " ".join(visible.split())[:limit]


def _python_file(entry: dict) -> SourceFile | None:
    """Keep what is needed to read a .py blob later. Entries without valid identifiers are left out."""
    path, sha, size, mode = (entry.get(key) for key in ("path", "sha", "size", "mode"))
    if (path.lower().endswith(".py") and len(path) <= MAX_PATH_CHARS and isinstance(sha, str)
            and _SHA.fullmatch(sha) and isinstance(size, int) and size >= 0 and isinstance(mode, str)):
        return SourceFile(path=path, sha=sha, size=size, mode=mode)
    return None


def summarize_tree(entries: list, truncated: bool = False) -> TreeSummary:
    files, dirs, source = [], 0, 0
    readme, tests, dependencies, ci, python_files = [], [], [], [], []
    for entry in entries:
        if entry.get("type") == "tree":
            dirs += 1
        if entry.get("type") != "blob":
            continue
        raw = entry["path"]
        path, shown = PurePosixPath(raw), clean(raw, 400)
        files.append(shown)
        if candidate := _python_file(entry):
            python_files.append(candidate)
        folders = [part.lower() for part in path.parts[:-1]]
        if IGNORED_DIRS.intersection(folders):
            continue
        name, lower = path.name.lower(), raw.lower()
        is_source = path.suffix.lower() in SOURCE_SUFFIXES
        source += is_source
        if (name == "readme" or name.startswith("readme.")) and folders in ([], [".github"], ["docs"]):
            readme.append(shown)
        if is_source and name != "__init__.py" and (TEST_DIRS.intersection(folders) or _TEST_NAME.search(name)
                          or _JVM_TEST_NAME.search(path.name)):
            tests.append(shown)
        if name in DEPENDENCY_FILES or (name.startswith("requirements") and name.endswith(".txt")) \
                or name.endswith(".csproj"):
            dependencies.append(shown)
        if lower in CI_FILES or (lower.startswith(".github/workflows/") and name.endswith((".yml", ".yaml"))):
            ci.append(shown)
    return TreeSummary(truncated=truncated, total_files=len(files), total_dirs=dirs, source_files=source,
                       files=sorted(files, key=str.lower)[:MAX_LISTED_FILES],
                       readme=sorted(readme, key=len), tests=tests, dependencies=sorted(dependencies, key=len), ci=ci,
                       python_files=python_files[:MAX_PYTHON_FILES])


def language_shares(data: dict) -> list[LanguageShare]:
    sizes = {clean(name, 60): int(size) for name, size in data.items() if int(size) > 0}
    total = sum(sizes.values())
    return [LanguageShare(name=name, bytes=size, percent=size / total * 100)
            for name, size in sorted(sizes.items(), key=lambda item: -item[1])]


def _sha(value) -> str:
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ValueError("Not a commit identifier")
    return value


def analyze_repository(ref: RepoRef) -> RepoReport:
    """Fetch public metadata and the file listing of the default branch. At most four requests."""
    base = f"/repos/{ref.owner}/{ref.name}"
    try:
        meta = gh.get_json(base)
        if meta.get("private"):
            raise gh.RepoNotFound("Proof Lab reads public repositories only.")
        facts = dict(
            ref=ref,
            full_name=clean(meta["full_name"], 150),
            description=clean(meta.get("description"), 500),
            primary_language=clean(meta.get("language"), 60),
            stars=meta.get("stargazers_count", 0),
            forks=meta.get("forks_count", 0),
            updated_at=meta.get("updated_at"),
            default_branch=clean(meta.get("default_branch"), 255),
            is_fork=bool(meta.get("fork")),
            is_archived=bool(meta.get("archived")),
            fetched_at=datetime.now(timezone.utc),
        )
        try:
            commits = gh.get_json(f"{base}/commits?per_page=1")
        except gh.EmptyRepository:
            commits = []
        if commits == []:
            return RepoReport(**facts, is_empty=True)
        latest = commits[0]
        facts["latest_commit_sha"] = _sha(latest["sha"])
        facts["latest_commit_at"] = latest["commit"].get("committer", {}).get("date")
        facts["languages"] = language_shares(gh.get_json(f"{base}/languages"))
        try:
            # The tree of that exact commit, so structure and commit id always agree.
            listing = gh.get_json(f"{base}/git/trees/{_sha(latest['commit']['tree']['sha'])}?recursive=1",
                                  gh.MAX_TREE_BYTES)
            tree = summarize_tree(listing["tree"], bool(listing.get("truncated")))
        except gh.ResponseTooLarge:
            tree = TreeSummary(available=False)
        return RepoReport(**facts, tree=tree)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
        raise gh.GitHubUnavailable("GitHub returned data in an unexpected format.") from error
