"""Typed data for Resume Claim Verification. Statements about text and code only: no scores, no judgements."""
from enum import Enum

from pydantic import Field

from careerlens.evidence_models import Category, Finding, Frozen, TechnologyResult


class ClaimStatus(str, Enum):
    """What the analyzed files show about a technology the resume names. Listed in display order."""
    IMPLEMENTATION = Category.IMPLEMENTATION.value
    IMPORT_ONLY = Category.IMPORT_ONLY.value
    NONE = Category.NONE.value
    UNABLE = Category.UNABLE.value
    OUTSIDE = "Outside analyzer coverage"


class Excerpt(Frozen):
    text: str  # an exact substring of the resume
    clipped_start: bool = False
    clipped_end: bool = False


class SkillMention(Frozen):
    key: str
    name: str
    supported: bool  # the source analyzer has a rule for it
    count: int = Field(ge=1)
    excerpts: list[Excerpt]


class ResumeSkills(Frozen):
    claimed: list[SkillMention] = Field(default_factory=list)
    negated: list[SkillMention] = Field(default_factory=list)  # only ever mentioned as absent


class ClaimResult(Frozen):
    skill: SkillMention
    status: ClaimStatus
    findings: list[Finding] = Field(default_factory=list)
    explanation: str
    next_step: str


class Verification(Frozen):
    claims: list[ClaimResult]
    unclaimed: list[TechnologyResult]  # found in the code, not claimed in the resume

    def count(self, status: ClaimStatus) -> int:
        return sum(c.status is status for c in self.claims)
