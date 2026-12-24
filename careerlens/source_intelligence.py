"""Run an analysis over selected files and classify the evidence. No Streamlit here."""
from pathlib import PurePosixPath
from urllib.parse import quote

from careerlens import evidence_rules as rules
from careerlens import github_client as gh
from careerlens.code_analyzer import AnalysisTimeout
from careerlens.evidence_models import (Category, FileAnalysis, FileOutcome, Finding, SourceAnalysis,
                                        TechnologyResult)
from careerlens.proof_models import RepoReport, SourceFile
from careerlens.repo_analyzer import clean
from careerlens.source_fetcher import MAX_FILES, MAX_TOTAL_BYTES, exclusion_reason

_PARSE_REASONS = {"syntax_error": "Not valid Python for this analyzer (Python 3 syntax only)",
                  "too_complex": "Too large or complex to parse safely"}


def permalink(report: RepoReport, path: str, line: int) -> str:
    return f"{report.ref.url}/blob/{report.latest_commit_sha}/{quote(path, safe='/')}#L{line}"


def _local_modules(report: RepoReport, selected: list[SourceFile]) -> set:
    """Names the repository itself defines at places Python would import from."""
    roots = {PurePosixPath("."), PurePosixPath("src")} | {PurePosixPath(f.path).parent for f in selected}
    names = set()
    for file in report.tree.python_files:
        path = PurePosixPath(file.path)
        if path.parent in roots:
            names.add(path.stem)
        if path.name == "__init__.py" and path.parent.parent in roots:
            names.add(path.parent.name)
    return names


def _explain(name: str, hit, path: str) -> str:
    library = "an HTTP library" if hit.tech == "http" else name  # "HTTP requests" is not a library's name
    if hit.kind == "import":
        return (f"{clean(path, 200)} imports {library}. An import alone does not show that it is used."
                if hit.tech != "python" else "The file contains import statements.")
    times = f" ({hit.count} times)" if hit.count > 1 else ""
    if hit.tech == "python":
        return f"Python syntax tree contains: {hit.operation.lower()}{times}."
    return (f"The name is traced to an import of {library} and used as {clean(hit.operation, 120)}{times}, "
            f"first on line {hit.line}.")


def analyze_selected(report: RepoReport, paths: list[str], load, progress=lambda done, total: None) -> SourceAnalysis:
    """`load(ref, file)` returns a FileAnalysis; `progress` is called after each file is finished."""
    by_path = {f.path: f for f in report.tree.python_files}
    if not 0 < len(paths) <= MAX_FILES or len(set(paths)) != len(paths):
        raise ValueError(f"Select between 1 and {MAX_FILES} different files.")
    chosen = [by_path[p] for p in paths if p in by_path]
    if len(chosen) != len(paths) or any(exclusion_reason(f) for f in chosen):
        raise ValueError("That selection contains a file that cannot be analyzed.")
    if sum(f.size for f in chosen) > MAX_TOTAL_BYTES:
        raise ValueError("The selected files exceed 500 KB in total.")

    outcomes, results, stopped = [], [], ""
    for index, file in enumerate(chosen):
        reason = ""
        if stopped:
            reason = "Not requested after GitHub's rate limit was reached"
        else:
            try:
                analysis: FileAnalysis = load(report.ref, file)
                if analysis.status == "ok":
                    results.append((file.path, analysis))
                else:
                    reason = _PARSE_REASONS[analysis.status]
            except gh.RateLimited as error:
                stopped, reason = str(error), "GitHub's rate limit was reached"
            except (gh.GitHubError, AnalysisTimeout) as error:
                reason = str(error)
        outcomes.append(FileOutcome(path=file.path, analyzed=not reason, reason=reason))
        progress(index + 1, len(chosen))

    local = _local_modules(report, chosen)
    technologies = []
    for tech in rules.TECHNOLOGIES:
        shadowed = sorted({m.split(".")[0] for m in tech.imports} & local)
        findings = []
        for path, analysis in results:
            for hit in analysis.hits:
                if hit.tech != tech.id:
                    continue
                category = Category.IMPLEMENTATION if hit.kind == "use" else Category.IMPORT_ONLY
                findings.append(Finding(
                    technology=tech.name, category=category, path=path, line=hit.line, operation=clean(hit.operation, 120),
                    explanation=_explain(tech.name, hit, path), url=permalink(report, path, hit.line),
                    rule_id=hit.rule, count=hit.count))
        if tech.id == "python" and any(f.category is Category.IMPLEMENTATION for f in findings):
            # Import statements only matter for Python itself when a file holds nothing else.
            findings = [f for f in findings if f.category is Category.IMPLEMENTATION]
        note = ""
        if not results:
            category = Category.UNABLE
        elif shadowed and findings:
            category, findings = Category.UNABLE, []
            note = (f"The repository has its own module named {', '.join(shadowed)}, so imports of that name "
                    "cannot be attributed to the library.")
        elif any(f.category is Category.IMPLEMENTATION for f in findings):
            category = Category.IMPLEMENTATION
        else:
            category = Category.IMPORT_ONLY if findings else Category.NONE
        technologies.append(TechnologyResult(id=tech.id, name=tech.name, category=category, note=note,
                                             findings=sorted(findings, key=lambda f: (f.category.value, f.path, f.line))))
    return SourceAnalysis(commit_sha=report.latest_commit_sha, selected=list(paths), files=outcomes,
                          technologies=technologies, stopped_early=stopped)
