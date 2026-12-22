"""Downloadable Markdown, JSON and PDF reports."""
import io
import json
from datetime import datetime, timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether
from xml.sax.saxutils import escape
from careerlens.metrics import compute_coverage
from careerlens.models import Analysis


def build_json(a: Analysis) -> bytes:
    data = {"app": "Hirevia AI", "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "metrics": {k: v for k, v in compute_coverage(a).items() if k != "categories"},
            "analysis": a.model_dump()}
    return json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")


def build_markdown(a: Analysis) -> bytes:
    m = compute_coverage(a)
    lines = ["# Hirevia AI — Resume Match Report", "", "> Advisory analysis, not a hiring prediction.", "",
             f"**Requirements coverage:** {m['coverage']}% ({m['matched']}/{m['total']} matched)", "", a.summary, ""]
    for title, arr in [("Matched", a.matched), ("Uncertain", a.uncertain), ("Not demonstrated", a.not_demonstrated)]:
        lines += [f"## {title}", ""]
        for s in arr:
            lines += [f"- **{s.name}** ({s.priority}, {s.category}) — Evidence: {s.evidence or 'Not verified'}; {s.explanation}"]
        lines.append("")
    lines += ["## Strengths", ""] + [f"- {x}" for x in a.strengths]
    lines += ["", "## Suggested edits", ""]
    for x in a.improvements:
        lines += [f"- Original: {x.original}", f"  - Suggested: {x.suggested}", f"  - Reason: {x.reason}"]
    lines += ["", "## Learning roadmap", ""]
    for x in a.roadmap:
        lines += [f"- **{x.skill}** ({x.priority}): {x.why}. Starter project: {x.starter_project}"]
    lines += ["", "## Caveats", ""] + [f"- {x}" for x in a.caveats]
    return "\n".join(lines).encode("utf-8")


def build_pdf(a: Analysis) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=40, rightMargin=40,
                            topMargin=38, bottomMargin=38)
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle(name="HireviaTitle", parent=ss["Heading1"], fontSize=18,
                          leading=22, textColor=colors.HexColor("#B5223D"), spaceAfter=10))
    ss.add(ParagraphStyle(name="HireviaHeading", parent=ss["Heading2"], fontSize=12,
                          textColor=colors.HexColor("#852638"), spaceBefore=14, spaceAfter=8))
    ss.add(ParagraphStyle(name="HireviaText", parent=ss["BodyText"], fontSize=9,
                          leading=13, spaceAfter=7, alignment=TA_LEFT))
    story = [Paragraph("Hirevia AI — Resume Match Report", ss["HireviaTitle"])]
    m = compute_coverage(a)
    def para(t):
        return Paragraph(escape(str(t)).replace("\n", "<br/>"), ss["HireviaText"])
    story.append(para(f"Requirements coverage: {m['coverage']}% ({m['matched']} of {m['total']} requirements matched). Not a hiring prediction."))
    story.append(para(a.summary))
    for heading, items in [("Matched skills", a.matched), ("Uncertain skills", a.uncertain),
                           ("Not demonstrated", a.not_demonstrated)]:
        story.append(Paragraph(heading, ss["HireviaHeading"]))
        if not items:
            story.append(para("None identified"))
        for x in items:
            story.append(para(f"{x.name} — {x.priority} / {x.category}. Evidence: {x.evidence or 'Not verified'}. {x.explanation}"))
    for heading, items in [("Strengths", a.strengths), ("Caveats", a.caveats)]:
        story.append(Paragraph(heading, ss["HireviaHeading"]))
        for text in items:
            story.append(para("• " + text))
    story.append(Paragraph("Suggested edits", ss["HireviaHeading"]))
    for x in a.improvements:
        story.append(para(f"Original: {x.original}\nSuggested: {x.suggested}\nReason: {x.reason}"))
    story.append(Paragraph("Learning roadmap", ss["HireviaHeading"]))
    for x in a.roadmap:
        story.append(para(f"{x.skill} ({x.priority}): {x.why}. Starter project: {x.starter_project}"))
    doc.build(story)
    return buffer.getvalue()
