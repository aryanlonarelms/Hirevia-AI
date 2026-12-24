"""Typed data for Proof Lab. Facts about a repository only: no scores or skill judgements."""
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class RepoRef(Frozen):
    """A validated, lower-cased owner/name pair. Build it with github_client.parse_repo_url."""
    owner: str
    name: str

    @property
    def url(self) -> str:
        return f"https://github.com/{self.owner}/{self.name}"


class LanguageShare(Frozen):
    name: str
    bytes: int = Field(ge=0)
    percent: float = Field(ge=0, le=100)


class SourceFile(Frozen):
    """A Python blob as listed in the tree. `path` is the original, unmodified path."""
    path: str
    sha: str
    size: int = Field(ge=0)
    mode: str


class TreeSummary(Frozen):
    """Built from the tree listing alone; no file is downloaded to make it."""
    available: bool = True
    truncated: bool = False
    total_files: int = 0
    total_dirs: int = 0
    source_files: int = 0
    files: list[str] = Field(default_factory=list)
    readme: list[str] = Field(default_factory=list)
    tests: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    ci: list[str] = Field(default_factory=list)
    python_files: list[SourceFile] = Field(default_factory=list)

    @property
    def complete(self) -> bool:
        """Only a complete listing can show that something is absent."""
        return self.available and not self.truncated


class RepoReport(Frozen):
    ref: RepoRef
    full_name: str
    description: str = ""
    primary_language: str = ""
    languages: list[LanguageShare] = Field(default_factory=list)
    stars: int = Field(default=0, ge=0)
    forks: int = Field(default=0, ge=0)
    updated_at: datetime | None = None
    default_branch: str = ""
    latest_commit_sha: str = ""
    latest_commit_at: datetime | None = None
    is_fork: bool = False
    is_archived: bool = False
    is_empty: bool = False
    tree: TreeSummary = Field(default_factory=TreeSummary)
    fetched_at: datetime
