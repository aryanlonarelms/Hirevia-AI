"""Compare the skills a resume names with what source analysis found. No Streamlit, network or AI here.

The result says what the analyzed files contain. It never says who wrote them or how good anyone is.
"""
from careerlens.claim_models import ClaimResult, ClaimStatus, ResumeSkills, SkillMention, Verification
from careerlens.evidence_models import SourceAnalysis, TechnologyResult

# A small, honest way to add evidence for each technology the analyzer can check.
EXAMPLES = {
    "python": "a module with functions, classes or error handling",
    "pandas": "load a dataset with read_csv and summarise it",
    "numpy": "a calculation on NumPy arrays",
    "matplotlib": "draw a chart and save it",
    "plotly": "build an interactive chart",
    "streamlit": "a small interactive page",
    "flask": "a route that handles a request",
    "fastapi": "an endpoint with a typed request model",
    "django": "a model and a view that uses it",
    "sklearn": "train a small model and evaluate it",
    "tensorflow": "build and train a small network",
    "pytorch": "build and train a small network",
    "gemini": "a model call with input checks and error handling, with the key kept out of the code",
    "openai": "a model call with input checks and error handling, with the key kept out of the code",
    "pydantic": "validate incoming data with a model",
    "sqlite": "create a table and run parameterised queries",
    "sqlalchemy": "define a model and query it through a session",
    "http": "call an API with a timeout and handle a failed response",
    "unittest": "a few TestCase tests, including one for a failure",
    "pytest": "a few tests, including one for a failure",
    "pymupdf": "open a PDF and extract its text",
}

# Skills close to something the analyzer sees, where the difference is worth saying.
OUTSIDE_NOTES = {
    "rest-api": "Static analysis can see HTTP calls and web frameworks, but cannot verify that an API is RESTful.",
    "sql": "The analyzer can see SQLite and SQLAlchemy calls, but it does not read SQL queries.",
}
OUTSIDE_NOTE = "The analyzer reads Python source only and has no rule for this, so it says nothing either way."

_EXPLANATIONS = {
    ClaimStatus.IMPLEMENTATION: "Code in the analyzed files uses it.",
    ClaimStatus.IMPORT_ONLY: "It is imported, but no use of it was traced. An import alone does not show that it is used.",
    ClaimStatus.NONE: "None of the analyzed files import or use it. Files that were not selected might.",
    ClaimStatus.UNABLE: "None of the selected files could be analyzed, so nothing is known either way.",
}


def _explain(skill: SkillMention, status: ClaimStatus, result: TechnologyResult | None, skipped: int) -> str:
    if status is ClaimStatus.OUTSIDE:
        return OUTSIDE_NOTES.get(skill.key, OUTSIDE_NOTE)
    if result and result.note:
        return result.note
    text = _EXPLANATIONS[status]
    if skipped and status in (ClaimStatus.IMPORT_ONLY, ClaimStatus.NONE):
        text += f" {skipped} selected file(s) could not be analyzed, so there may be more."
    return text


def _next_step(skill: SkillMention, status: ClaimStatus) -> str:
    example = EXAMPLES.get(skill.key, "a small feature that calls it")
    return {
        ClaimStatus.IMPLEMENTATION: "Point reviewers to the linked lines, and use the README to say what that code "
                                    "does and which parts you wrote.",
        ClaimStatus.IMPORT_ONLY: f"If another file uses it, include that file. Otherwise add a real feature, for "
                                 f"example: {example}.",
        ClaimStatus.NONE: f"If this repository uses it, select that file and analyze again. If not, a small project "
                          f"would show it, for example: {example}.",
        ClaimStatus.UNABLE: "Check the reasons listed with the source evidence (syntax errors, size limits or a local "
                            "module with the same name), then analyze again.",
        ClaimStatus.OUTSIDE: "Link a project that uses it, with a README that explains the setup and what you built, "
                             "so a reviewer can check it.",
    }[status]


def verify(skills: ResumeSkills, analysis: SourceAnalysis) -> Verification:
    results = {t.id: t for t in analysis.technologies}
    claims = []
    for skill in skills.claimed:
        result = results.get(skill.key) if skill.supported else None
        if not skill.supported:
            status = ClaimStatus.OUTSIDE
        else:
            status = ClaimStatus(result.category.value) if result else ClaimStatus.UNABLE
        claims.append(ClaimResult(skill=skill, status=status, findings=result.findings if result else [],
                                  explanation=_explain(skill, status, result, analysis.skipped_count),
                                  next_step=_next_step(skill, status)))
    order = list(ClaimStatus)
    claims.sort(key=lambda c: order.index(c.status))  # stable, so resume order is kept within a status
    named = {s.key for s in skills.claimed}
    return Verification(claims=claims,
                        unclaimed=[t for t in analysis.technologies if t.findings and t.id not in named])
