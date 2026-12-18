"""
Link auditor and broken resource evaluator.

Enforces threshold rules from Masir spec:
- Upon 3 user reports or link audit failures, a learning resource is marked 'broken'.
- Broken resources are disqualified from roadmap synthesis and replaced with active alternatives.
"""

from dataclasses import dataclass
from uuid import UUID


@dataclass
class ResourceAuditState:
    """State tracking of a learning resource's health."""

    id: UUID
    title: str
    url: str
    status: str  # "active", "broken", "blocked"
    broken_reports_count: int = 0
    http_status_code: int | None = 200


class LinkAuditor:
    """Evaluates link health and threshold transitions."""

    BROKEN_THRESHOLD: int = 3

    def record_user_report(self, resource: ResourceAuditState) -> ResourceAuditState:
        """
        Record a new broken link report from a user.
        If threshold (3) is reached, status transitions to 'broken'.
        """
        resource.broken_reports_count += 1
        if resource.broken_reports_count >= self.BROKEN_THRESHOLD:
            resource.status = "broken"
        return resource

    def evaluate_http_status(
        self, resource: ResourceAuditState, status_code: int
    ) -> ResourceAuditState:
        """
        Evaluate HTTP response code from automated link crawler.
        404 (Not Found), 410 (Gone), or 5xx failures mark resource as broken.
        """
        resource.http_status_code = status_code
        if status_code in (404, 410, 502, 503):
            resource.status = "broken"
        elif status_code == 403:
            resource.status = "blocked"
        return resource

    def should_replace_in_roadmap(self, resource: ResourceAuditState) -> bool:
        """Returns True if the resource is broken/blocked and must be swapped."""
        return resource.status in ("broken", "blocked")
