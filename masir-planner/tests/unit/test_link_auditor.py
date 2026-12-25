"""
Unit tests for broken link reporting threshold and auditor.

Verifies:
- 1 user report -> status remains active, count = 1
- 2 user reports -> status remains active, count = 2
- 3 user reports -> status changes to broken, triggers roadmap replacement
- HTTP 404/410 crawler results immediately transition status to broken
"""

from uuid import uuid4

from planner.catalog.link_auditor import LinkAuditor, ResourceAuditState


def test_broken_link_threshold_three_reports():
    """Verify that reaching exactly 3 user reports marks the resource as broken."""
    auditor = LinkAuditor()
    resource = ResourceAuditState(
        id=uuid4(),
        title="آموزش داکر",
        url="https://example.com/docker",
        status="active",
        broken_reports_count=0,
    )

    # 1st report
    auditor.record_user_report(resource)
    assert resource.broken_reports_count == 1
    assert resource.status == "active"
    assert not auditor.should_replace_in_roadmap(resource)

    # 2nd report
    auditor.record_user_report(resource)
    assert resource.broken_reports_count == 2
    assert resource.status == "active"
    assert not auditor.should_replace_in_roadmap(resource)

    # 3rd report -> Threshold reached!
    auditor.record_user_report(resource)
    assert resource.broken_reports_count == 3
    assert resource.status == "broken"
    assert auditor.should_replace_in_roadmap(resource)


def test_http_404_marks_broken():
    """Verify crawler receiving 404 marks resource as broken immediately."""
    auditor = LinkAuditor()
    resource = ResourceAuditState(
        id=uuid4(),
        title="کتاب پایتون",
        url="https://example.com/python-book",
        status="active",
    )

    auditor.evaluate_http_status(resource, 404)
    assert resource.status == "broken"
    assert auditor.should_replace_in_roadmap(resource)


def test_http_403_marks_blocked():
    """Verify crawler receiving 403 (geo-blocked or forbidden) marks resource as blocked."""
    auditor = LinkAuditor()
    resource = ResourceAuditState(
        id=uuid4(),
        title="دوره کورسرا",
        url="https://coursera.org/specialization",
        status="active",
    )

    auditor.evaluate_http_status(resource, 403)
    assert resource.status == "blocked"
    assert auditor.should_replace_in_roadmap(resource)
