"""Tests for the deterministic scoring and remediation model."""

from __future__ import annotations

import pytest

from backend import scorer
from backend.scanner import Issue


def make_issue(check_id: str, severity: str = "medium", category: str = "Headers") -> Issue:
    return Issue(check_id, "title", category, severity, "description")


@pytest.mark.parametrize(
    ("score", "grade"),
    [(100, "A"), (90, "A"), (89, "B"), (80, "B"), (79, "C"), (70, "C"), (69, "D"), (60, "D"), (59, "F"), (0, "F")],
)
def test_grade_boundaries(score: int, grade: str) -> None:
    assert scorer.grade_for(score) == grade


def test_weights_are_positive_and_known() -> None:
    assert scorer.weight_for("files.env") == 12
    assert scorer.weight_for("not.a.check") == scorer.DEFAULT_WEIGHT
    assert all(weight > 0 for weight in scorer.WEIGHTS.values())


def test_score_is_clamped_to_zero() -> None:
    issues = [make_issue("files.env", "critical", "Exposed Files") for _ in range(12)]
    score, grade, _ = scorer.score_issues(issues)
    assert score == 0
    assert grade == "F"


def test_empty_scan_scores_one_hundred() -> None:
    score, grade, breakdown = scorer.score_issues([])
    assert score == 100
    assert grade == "A"
    assert all(section["penalty"] == 0 for section in breakdown)
    assert all(section["earned"] == section["maximum"] for section in breakdown)


def test_category_penalty_is_capped_at_the_maximum() -> None:
    issues = [make_issue("files.env", "critical", "Exposed Files") for _ in range(5)]
    breakdown = {section["category"]: section for section in scorer.category_penalties(issues)}
    exposed = breakdown["Exposed Files"]
    assert exposed["penalty"] == scorer.CATEGORY_MAXIMUMS["Exposed Files"]
    assert exposed["earned"] == 0
    assert exposed["failed_checks"] == 5


def test_every_weighted_check_maps_to_both_server_fixes() -> None:
    missing = [check_id for check_id in scorer.WEIGHTS if check_id not in scorer.FIXES]
    assert missing == []
    for check_id, fixes in scorer.FIXES.items():
        assert fixes.get("nginx"), f"{check_id} has no Nginx remediation"
        assert fixes.get("apache"), f"{check_id} has no Apache remediation"


def test_findings_carry_weight_severity_and_remediation() -> None:
    issue = make_issue("header.csp.missing", "high")
    finding = scorer.build_findings([issue])[0]
    assert finding["check_id"] == "header.csp.missing"
    assert finding["weight"] == scorer.WEIGHTS["header.csp.missing"]
    assert finding["severity"] == "high"
    assert "Content-Security-Policy" in finding["fix_nginx"]
    assert finding["fix_apache"]


def test_findings_are_sorted_by_severity_then_weight() -> None:
    findings = scorer.build_findings(
        [
            make_issue("header.referrer.missing", "low"),
            make_issue("files.env", "critical", "Exposed Files"),
            make_issue("header.csp.missing", "high"),
            make_issue("header.server.disclosure", "info"),
        ]
    )
    ordered = scorer.sort_findings(findings)
    assert [item["check_id"] for item in ordered] == [
        "files.env",
        "header.csp.missing",
        "header.referrer.missing",
        "header.server.disclosure",
    ]


def test_severity_counts_include_every_level() -> None:
    findings = scorer.build_findings(
        [make_issue("files.env", "critical", "Exposed Files"), make_issue("mixed.content", "high", "Mixed Content")]
    )
    counts = scorer.severity_counts(findings)
    assert counts == {"critical": 1, "high": 1, "medium": 0, "low": 0, "info": 0}
