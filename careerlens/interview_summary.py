"""Compute one local scorecard from completed turns. No prompts or answer text in the result."""
from dataclasses import dataclass
from typing import Sequence

from careerlens.answer_models import DIMENSIONS, Evaluation

PRACTICE = {
    "technical_accuracy": "Check one claim with a small example. Give the input, predicted output and actual result.",
    "conceptual_understanding": "Explain why the operation works. Change one input and predict what happens next.",
    "clarity": "Lead with a one-sentence answer. Walk through one example and remove any unrelated detail.",
    "completeness": "Answer every part of the prompt. Include one edge case and explain how you would test it.",
}
EXERCISES = {
    "Technical concepts": "Explain the operation in plain language and give a concrete example.",
    "Implementation explanation": "Trace one input through the operation and describe where its output goes.",
    "Design decisions": "Name one alternative and a constraint that would make you choose it.",
    "Debugging": "Reproduce one failure and describe a test that would catch it again.",
    "Optimization": "Choose a baseline, change one thing and measure the same workload again.",
}


@dataclass(frozen=True)
class Turn:
    category: str
    status: str
    percent: int | None


@dataclass(frozen=True)
class Summary:
    technology: str
    level: str
    turns: tuple[Turn, ...]
    score: int | None
    averages: tuple[tuple[str, float], ...]
    highlights: tuple[tuple[str, str], ...]

    @property
    def evaluated(self):
        return sum(t.percent is not None for t in self.turns)

    @property
    def answered(self):
        return sum(t.status != "Skipped" for t in self.turns)

    @property
    def coverage(self):
        return f"{self.evaluated} of {len(self.turns)} evaluated"

    @property
    def score_text(self):
        return "Unscored" if self.score is None else f"{self.score}%"

    @property
    def note(self):
        if not self.evaluated:
            return "No answers were evaluated. Saved and skipped questions have no score."
        if self.evaluated < len(self.turns):
            return f"Based on {self.evaluated} evaluated answer{'s' if self.evaluated != 1 else ''} only. " \
                   "Saved and skipped questions are excluded."
        return "Each question and each of the four criteria carry equal weight."


def summarize(technology: str, level: str, results: Sequence[tuple[str, bool, Evaluation | None]]) -> Summary:
    """Each input is (question category, answered, optional validated evaluation)."""
    turns, marks = [], {}
    for i, (category, answered, feedback) in enumerate(results, 1):
        if answered and feedback is not None:
            marks[i] = feedback
            turns.append(Turn(category, "Evaluated", feedback.overall_percent))
        else:
            turns.append(Turn(category, "Saved" if answered else "Skipped", None))

    count = len(marks)
    score, averages, notes = None, (), []
    if count:
        totals = {key: sum(getattr(f, key) for f in marks.values()) for key, _ in DIMENSIONS}
        # Round once, half up, using the raw marks rather than rounded question percentages.
        possible = 10 * len(DIMENSIONS) * count
        score = (100 * sum(totals.values()) + possible // 2) // possible
        averages = tuple((label, totals[key] / count) for key, label in DIMENSIONS)
        high, low = max(totals.values()), min(totals.values())
        best = [label for key, label in DIMENSIONS if totals[key] == high]
        if high == low:
            notes.append(("Score pattern", f"All four criteria averaged {high / count:.1f}/10."))
        else:
            notes.append(("Highest average", f"{' and '.join(best)} averaged {high / count:.1f}/10."))
        if low < count * 10:
            # Break a tie by picking one concrete response to revisit.
            key, label = next((k, title) for k, title in DIMENSIONS if totals[k] == low)
            index = min(marks, key=lambda n: getattr(marks[n], key))
            notes.append((f"Practise {label.lower()} · Q{index}", PRACTICE[key]))
        else:
            notes.append(("Stretch goal", "Try a harder example. Explain a trade-off and test an edge case."))

    pending = next((i for i, t in enumerate(turns, 1) if t.status == "Skipped"), None)
    if pending is None:
        pending = next((i for i, t in enumerate(turns, 1) if t.status == "Saved"), None)
    if pending is not None:
        topic = turns[pending - 1].category
        notes.append((f"Try Q{pending} · {topic}", EXERCISES.get(topic, "Give an example and verify its result.")))
    if not count:
        notes.append(("Get feedback", "In your next interview, evaluate one answer before saving it to see the four marks."))
    return Summary(technology, level, tuple(turns), score, averages, tuple(notes))
