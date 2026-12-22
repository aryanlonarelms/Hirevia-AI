"""Progress state for sidebar."""
from dataclasses import dataclass


@dataclass
class Progress:
    resume_ready: bool = False
    job_ready: bool = False
    analysis_ready: bool = False

    @property
    def percent(self) -> int:
        return 100 if self.analysis_ready else 67 if self.resume_ready and self.job_ready else 33 if self.resume_ready or self.job_ready else 0
