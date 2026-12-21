import pytest

from backend.app.services.conflict_detector import (
    detect_conflicts,
    detect_polarity,
)


def make_evidence(evidence_id, content):
    return {
        "evidence_id": evidence_id,
        "document_id": evidence_id.split("-")[0],
        "document_name": f"{evidence_id}.txt",
        "content": content,
    }


def test_detects_opposing_permission_statements():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays."
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays."
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 1
    assert result["conflicts"][0]["conflict_type"] == "permission"


def test_detects_opposing_obligation_statements():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must submit expense reports within 30 days."
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees must not submit expense reports within 30 days."
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 1
    assert result["conflicts"][0]["conflict_type"] == "obligation"


def test_does_not_flag_statements_with_same_polarity():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays."
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may work remotely on Mondays."
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_does_not_flag_unrelated_topics():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays."
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not claim travel expenses."
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_skips_evidence_with_identical_ids():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays."
        ),
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may not work remotely on Fridays."
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_ambiguous_polarity_is_not_classified():
    statement = (
        "Employees may work remotely but may not work remotely on Fridays."
    )

    category, polarity = detect_polarity(statement)

    assert category is None
    assert polarity is None


def test_empty_evidence_returns_zero_conflicts():
    result = detect_conflicts([])

    assert result["total_evidence_compared"] == 0
    assert result["potential_conflict_count"] == 0
    assert result["conflicts"] == []
