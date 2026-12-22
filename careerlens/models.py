"""Typed representation of structured model output."""
from typing import Literal
from pydantic import BaseModel, Field


class Skill(BaseModel):
    name: str
    category: str = "Other"
    priority: Literal["Required", "Preferred"] = "Required"
    evidence: str = ""
    explanation: str = ""


class Improvement(BaseModel):
    original: str = ""
    suggested: str = ""
    reason: str = ""


class Roadmap(BaseModel):
    skill: str
    priority: Literal["High", "Medium", "Low"] = "Medium"
    why: str = ""
    starter_project: str = ""


class Analysis(BaseModel):
    summary: str = ""
    matched: list[Skill] = Field(default_factory=list)
    uncertain: list[Skill] = Field(default_factory=list)
    not_demonstrated: list[Skill] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[Improvement] = Field(default_factory=list)
    roadmap: list[Roadmap] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
