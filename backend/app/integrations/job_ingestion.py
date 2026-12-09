"""
Pluggable job-data ingestion interface and permitted source configuration
for future market trend analysis (Phase 1 foundation task).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class PermittedJobSource:
    source_id: str
    name: str
    api_base_url: str
    requires_api_key: bool = True
    enabled: bool = False


PERMITTED_JOB_SOURCES: List[PermittedJobSource] = [
    PermittedJobSource(
        source_id="adzuna",
        name="Adzuna Public Jobs API",
        api_base_url="https://api.adzuna.com/v1/api/jobs",
    ),
    PermittedJobSource(
        source_id="remotive",
        name="Remotive Public API",
        api_base_url="https://remotive.com/api/remote-jobs",
        requires_api_key=False,
    ),
]


class JobIngestionProvider(ABC):
    @abstractmethod
    def fetch_postings(self, query: str, limit: int = 20) -> list[dict]:
        """Fetch job postings from a permitted source."""
        pass
