"""Build interview practice questions from implementation findings. Deterministic and local.

A question is only ever about an operation the analyzer traced. Imports alone never produce one,
and no wording assumes who wrote the code.
"""
from careerlens import question_bank as bank
from careerlens.claim_models import ResumeSkills
from careerlens.evidence_models import Category, Finding, Frozen, SourceAnalysis, TechnologyResult
from careerlens.graph_data import NAMED, NOT_NAMED, RULED_OUT, resume_status
from careerlens.repo_analyzer import clean

MAX_QUESTIONS = 5
SHARED_WHERE = "the referenced line"  # stands in for the file and line outside the app
RESUME_REASONS = {
    NAMED: "Your resume names {name}, so an interviewer may well ask about it.",
    NOT_NAMED: "Your resume does not name {name}, but the code uses it.",
    RULED_OUT: "Your resume does not claim {name}, so be ready to say how familiar you are with it.",
    "": "",
}


class Question(Frozen):
    category: str
    level: str
    technology: str
    text: str
    shareable: str  # the same question without the file or line
    why: str
    path: str
    line: int
    url: str
    guidance: list[str]


def _implemented(technology: TechnologyResult) -> list[Finding]:
    return [f for f in technology.findings if f.category is Category.IMPLEMENTATION]


def practice_technologies(analysis: SourceAnalysis, skills: ResumeSkills | None) -> list[TechnologyResult]:
    """Technologies with a traced use: those the resume names first, and plain Python after libraries."""
    named = {s.key for s in skills.claimed} if skills else set()
    return sorted((t for t in analysis.technologies if _implemented(t)),
                  key=lambda t: (t.id not in named, t.id == "python", t.name.lower()))


def _evidence(technology: TechnologyResult) -> list[Finding]:
    """One finding per operation first, so that questions spread over different code."""
    ordered = sorted(_implemented(technology),
                     key=lambda f: (f.rule_id == "PY.CALL", f.path, f.line, f.operation))
    first, again, seen = [], [], set()
    for finding in ordered:
        (again if finding.operation in seen else first).append(finding)
        seen.add(finding.operation)
    return first + again


def _does(technology_id: str, finding: Finding) -> str:
    operation = finding.operation
    if technology_id == "python":
        return bank.PYTHON_PHRASES.get(finding.rule_id) or f"makes a {operation.lower()}"
    if operation.startswith("decorator "):
        return f"applies the {operation}"
    if operation.startswith("subclass of "):
        return f"defines a {operation}"
    return f"calls {operation}"


def _topic(technology_id: str, finding: Finding) -> bank.Topic:
    if technology_id == "python":
        return bank.PYTHON_TOPICS.get(finding.rule_id, bank.OTHER_PYTHON)
    return bank.TOPICS.get(technology_id, bank.OTHER_PYTHON)


def _guidance(category: str, level: int, topic: bank.Topic, technology_id: str, finding: Finding) -> list[str]:
    points = {
        "Technical concepts": list(topic.ideas),
        "Implementation explanation": ["The inputs, the output and where the output goes",
                                       "What happens if an input is missing or wrong",
                                       "How a test would show it works"],
        "Design decisions": [f"The problem this solves, compared with {topic.alternative}",
                             "Constraints: data size, users, maintenance",
                             "What would make you choose differently"],
        "Debugging": list(topic.checks) + ["Change one thing at a time and add a regression test"],
        "Optimization": ["Measure before changing anything"] + list(topic.fixes),
    }[category]
    name = finding.operation.removesuffix("()").split(".")[-1].split("@")[-1]
    special = bank.OPERATION_POINTS.get((technology_id, name))
    return ([special] if special else []) + points + [bank.LEVEL_POINTS[level]]


def generate_questions(technology: TechnologyResult, level: str,
                       skills: ResumeSkills | None = None) -> list[Question]:
    """One question per category, at most five. The same input always gives the same questions."""
    evidence = _evidence(technology)
    if not evidence:
        return []
    step = bank.LEVELS.index(level)
    reason = RESUME_REASONS[resume_status(technology.id, skills)].format(name=technology.name)
    questions = []
    for number, category in enumerate(bank.CATEGORIES[:MAX_QUESTIONS]):
        finding = evidence[number % len(evidence)]
        path = clean(finding.path, 200)
        where = f"{path}, line {finding.line}"
        exercise = bank.CALL_EXERCISES.get((technology.id, finding.operation), {}).get(category)
        if exercise:
            text, shareable = (exercise.prompts[step].format(where=w, call=finding.operation)
                               for w in (where, SHARED_WHERE))
            why = f"{exercise.purpose} {reason}".strip()
            guidance = [*exercise.hints, bank.LEVEL_POINTS[step]]
        else:
            topic = _topic(technology.id, finding)
            does = _does(technology.id, finding)
            template = bank.TEMPLATES[category][step]
            # Keep the operation visible even when the file and line are removed for evaluation.
            context = "" if "{does}" in template else f" ({finding.operation})"
            text, shareable = (template.format(
                where=w + context, does=does, name=technology.name,
                alternative=topic.alternative, bug=topic.bug, cost=topic.cost) for w in (where, SHARED_WHERE))
            why = (f"The analyzer traced this in {path} at line {finding.line}: the code {does}. "
                   f"It is a concrete place to {bank.PURPOSES[category]}. {reason}").strip()
            guidance = _guidance(category, step, topic, technology.id, finding)
        questions.append(Question(
            category=category, level=level, technology=technology.name, text=text, shareable=shareable, why=why,
            path=finding.path, line=finding.line, url=finding.url,
            guidance=guidance))
    return questions
