"""Structured feedback from Gemini on one practice answer. Every field is required: nothing is filled in."""
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

Score = Annotated[int, Field(ge=0, le=10, strict=True)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

# Field name and on-screen label, in display order. All four weigh the same.
DIMENSIONS = (("technical_accuracy", "Technical accuracy"), ("conceptual_understanding", "Conceptual understanding"),
              ("clarity", "Clarity"), ("completeness", "Completeness"))


class Evaluation(BaseModel):
    technical_accuracy: Score
    conceptual_understanding: Score
    clarity: Score
    completeness: Score
    overall_feedback: Text
    strengths: list[Text]
    missing_concepts: list[Text]
    technical_corrections: list[Text]
    improved_answer: Text
    follow_up_question: Text

    @property
    def overall_percent(self) -> int:
        """Worked out here, never taken from the model. Halves round up."""
        total = sum(getattr(self, name) for name, _ in DIMENSIONS)
        return int(total * 100 / (10 * len(DIMENSIONS)) + 0.5)
