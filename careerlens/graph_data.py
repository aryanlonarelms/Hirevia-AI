"""Turn source analysis into the nodes and links of the evidence graph. No Streamlit or Plotly here.

A link exists only where the analyzer reported a finding for that technology in that file.
A resume mention labels a technology; it never creates a node or a link.
"""
from collections import Counter
from pathlib import PurePosixPath

from careerlens.claim_models import ResumeSkills
from careerlens.evidence_models import Category, Finding, Frozen, SourceAnalysis

NAMED, RULED_OUT, NOT_NAMED = "named", "ruled_out", "not_named"
LABEL_CHARS = 16


class Link(Frozen):
    tech: str
    path: str
    category: Category  # implementation if any finding in this file is one, otherwise import only
    findings: list[Finding]


class TechNode(Frozen):
    id: str
    name: str
    category: Category  # the strongest among its links in this view
    resume: str = ""  # empty when there is no resume


class EvidenceGraph(Frozen):
    technologies: list[TechNode]
    files: list[str]
    links: list[Link]


def _resume_status(tech_id: str, skills: ResumeSkills | None) -> str:
    if skills is None:
        return ""
    if any(s.key == tech_id for s in skills.claimed):
        return NAMED
    return RULED_OUT if any(s.key == tech_id for s in skills.negated) else NOT_NAMED


def _links(analysis: SourceAnalysis, category: Category | None, focus: str) -> list[Link]:
    links = []
    for technology in analysis.technologies:
        if focus and technology.id != focus:
            continue
        by_file = {}
        for f in technology.findings:  # keyed so that a repeated finding counts once
            by_file.setdefault(f.path, {})[(f.category, f.line, f.operation, f.rule_id)] = f
        for path, unique in by_file.items():
            findings = sorted(unique.values(),
                              key=lambda f: (f.category is not Category.IMPLEMENTATION, f.line, f.operation))
            if category in (None, findings[0].category):
                links.append(Link(tech=technology.id, path=path, category=findings[0].category, findings=findings))
    return links


def build_graph(analysis: SourceAnalysis, skills: ResumeSkills | None = None, category: Category | None = None,
                focus: str = "") -> EvidenceGraph:
    """The overview, or one technology (`focus`), optionally limited to one evidence category."""
    links = _links(analysis, category, focus)
    connected = {link.path for link in links}
    # The full overview also shows analyzed files where nothing was traced, so they do not seem to be missing.
    whole = not focus and category is None
    files = sorted((f.path for f in analysis.files if f.analyzed and (whole or f.path in connected)),
                   key=lambda p: (p.lower(), p))
    row = {path: index for index, path in enumerate(files)}

    nodes = []
    for technology in analysis.technologies:
        own = [link for link in links if link.tech == technology.id]
        if not own:
            continue
        strongest = (Category.IMPLEMENTATION if any(k.category is Category.IMPLEMENTATION for k in own)
                     else Category.IMPORT_ONLY)
        place = sum(row[k.path] for k in own) / len(own)
        nodes.append((place, technology.name.lower(), TechNode(
            id=technology.id, name=technology.name, category=strongest,
            resume=_resume_status(technology.id, skills))))
    # Each technology sits near its files, which keeps crossing lines down and never depends on chance.
    return EvidenceGraph(technologies=[node for *_, node in sorted(nodes, key=lambda n: n[:2])],
                         files=files, links=links)


def positions(count: int, rows: int) -> list[float]:
    """Evenly spread rows. `rows` is at least `count`, so neighbours are never closer than one row."""
    return [(index + 0.5) * rows / count for index in range(count)]


def _shorten(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    head = (limit - 1) // 3
    return f"{text[:head]}…{text[-(limit - 1 - head):]}"  # the end of a file name tells files apart


def short_labels(paths: list[str], limit: int = LABEL_CHARS) -> dict[str, str]:
    """A short, unique label for each path. The full path is in the hover text and the list."""
    names = Counter(PurePosixPath(p).name for p in paths)
    labels = {}
    for path in paths:
        pure = PurePosixPath(path)
        text = pure.name if names[pure.name] == 1 else "/".join(pure.parts[-2:])
        labels[path] = _shorten(text, limit)
    repeated = {label for label, n in Counter(labels.values()).items() if n > 1}
    for number, path in enumerate(paths, 1):
        if labels[path] in repeated:
            labels[path] = f"{number}. {_shorten(PurePosixPath(path).name, limit - 3)}"
    return labels
