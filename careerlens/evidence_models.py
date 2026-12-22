"""Typed results of source analysis. They hold locations and operation names, never source code."""
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Category(str, Enum):
    IMPLEMENTATION = "Implementation detected"
    IMPORT_ONLY = "Import only"
    NONE = "No evidence in analyzed files"
    UNABLE = "Unable to analyze"


class Hit(Frozen):
    """One operation found in one file, as reported by the isolated parser."""
    tech: str
    kind: Literal["use", "import"]
    operation: str
    line: int = Field(ge=1)
    rule: str
    count: int = Field(ge=1)


class FileAnalysis(Frozen):
    status: Literal["ok", "syntax_error", "too_complex"]
    hits: list[Hit] = Field(default_factory=list)


class Finding(Frozen):
    technology: str
    category: Category
    path: str
    line: int
    operation: str
    explanation: str
    url: str
    rule_id: str
    count: int = 1


class TechnologyResult(Frozen):
    id: str
    name: str
    category: Category
    findings: list[Finding] = Field(default_factory=list)
    note: str = ""


class FileOutcome(Frozen):
    path: str
    analyzed: bool
    reason: str = ""


class SourceAnalysis(Frozen):
    commit_sha: str
    selected: list[str]
    files: list[FileOutcome]
    technologies: list[TechnologyResult]
    stopped_early: str = ""

    @property
    def analyzed_count(self) -> int:
        return sum(f.analyzed for f in self.files)

    @property
    def skipped_count(self) -> int:
        return len(self.files) - self.analyzed_count
