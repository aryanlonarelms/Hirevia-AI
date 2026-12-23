"""Render a one-page scorecard from aggregate marks and fixed practice prompts only."""
from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from careerlens.interview_summary import Summary

INK, MUTED, RED, GREEN = "#201B26", "#625C68", "#B82843", "#106A58"
HAIR, SHADE = "#E7E2E6", "#F5F2F4"
W, H = A4
PAD = 40
END = W - PAD


def interview_pdf(summary: Summary, *, sample: bool = False) -> bytes:
    """Five rows, four dimensions and at most three coaching notes fit on A4."""
    buf = BytesIO()
    c = Canvas(buf, pagesize=A4, pageCompression=1)
    c.setAuthor("Hirevia AI")
    c.setTitle("Mock interview | Practice report")

    def text(x, y, value, size=10, color=INK, bold=False, right=False):
        c.setFillColor(HexColor(color))
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        (c.drawRightString if right else c.drawString)(x, H - y, value)

    def box(x, y, width, height, color, radius=0):
        c.setFillColor(HexColor(color))
        c.roundRect(x, H - y - height, width, height, radius, fill=1, stroke=0)

    box(0, 0, W, 5, RED)
    box(PAD, 30, 23, 23, RED, 6)
    text(46, 47, "H", 15, "#FFFFFF", True)
    text(71, 47, "Hirevia AI", 14, INK, True)
    text(END, 46, "SAMPLE  /  ILLUSTRATIVE DATA" if sample else "INTERVIEW DEFENSE", 9, RED, True, True)
    text(PAD, 91, "Mock interview", 28, INK, True)
    text(END, 90, f"{summary.technology}   /   {summary.level}", 11, MUTED, True, True)
    box(PAD, 110, END - PAD, 86, INK, 10)
    text(56, 134, "PRACTICE SCORE", 8, "#FFBDCB", True)
    text(56, 174, summary.score_text, 29 if summary.score is not None else 21, "#FFFFFF", True)
    text(220, 143, summary.coverage, 16, "#FFFFFF", True)
    text(220, 166, f"{summary.answered} answered    /    {len(summary.turns)-summary.answered} skipped",
         11, "#EAE2E8")
    text(PAD, 214, summary.note, 9.5, MUTED)

    text(PAD, 249, "Average marks", 15, INK, True)
    text(END, 248, "OUT OF 10", 8, MUTED, True, True)
    if summary.averages:
        for i, (label, value) in enumerate(summary.averages):
            y = 275 + i * 22
            text(PAD, y, label, 10)
            box(196, y - 7, 312, 6, SHADE, 3)
            if value:
                box(196, y - 7, 312 * value / 10, 6, RED, min(3, 15 * value))
            text(END, y, f"{value:.1f}", 10, INK, True, True)
    else:
        box(PAD, 262, END - PAD, 57, SHADE, 7)
        text(54, 284, "No marks yet", 11, INK, True)
        text(54, 302, "The four criteria appear here after at least one answer has been evaluated.", 10, MUTED)

    text(PAD, 381, "Question review", 15, INK, True)
    text(397, 380, "STATUS", 8, MUTED, True)
    text(END, 380, "SCORE", 8, MUTED, True, True)
    for i, row in enumerate(summary.turns):
        y = 410 + i * 26
        box(PAD, y - 17, END - PAD, 0.6, HAIR)
        text(PAD, y, f"Q{i + 1}", 10, RED, True)
        text(78, y, row.category, 10)
        text(397, y, row.status, 10, GREEN if row.percent is not None else MUTED)
        text(END, y, "-" if row.percent is None else f"{row.percent}%", 10, INK, True, True)

    text(PAD, 555, "Next practice session", 15, INK, True)
    for i, (title, instruction) in enumerate(summary.highlights):
        y = 583 + 58 * i
        box(PAD, y - 9, 3, 31, RED, 1)
        text(52, y, title, 10.5, INK, True)
        for j, line in enumerate(simpleSplit(instruction, "Helvetica", 10, END - 52)):
            text(52, y + 16 + j * 13, line, 10, MUTED)

    box(PAD, 763, END - PAD, 0.7, HAIR)
    text(PAD, 781, "Scores use the original marks, weighted equally and rounded once.", 9, MUTED)
    text(PAD, 797, "AI feedback can be wrong. Use it for practice only.", 9, MUTED)
    text(END, 797, "1  /  1", 9, RED, True, True)
    c.showPage()
    c.save()
    return buf.getvalue()
