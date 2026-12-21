
import pytest

from backend.app.services.claim_conflict_validator import (
    validate_claim_conflicts,
)


def make_evidence(evidence_id, content):
    return {
        "evidence_id": evidence_id,
        "document_id": evidence_id.split("-")[0],
        "document_name": f"{evidence_id}.txt",
        "content": content,
    }


def test_detects_conflict_between_claim_citations():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1", "DOC-2-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
    ]

    result = validate_claim_conflicts(claims, evidence)

    assert result["is_conflict_free"] is False
    assert result["total_claims"] == 1
    assert result["conflicting_claims"] == [
        "Employees may work remotely on Fridays."
    ]
    assert result["results"][0]["has_conflict"] is True


def test_accepts_claim_with_consistent_cited_evidence():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1", "DOC-2-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
    ]

    result = validate_claim_conflicts(claims, evidence)

    assert result["is_conflict_free"] is True
    assert result["conflicting_claims"] == []
    assert result["results"][0]["has_conflict"] is False


def test_ignores_conflicts_in_uncited_retrieved_evidence():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
    ]

    result = validate_claim_conflicts(claims, evidence)

    assert result["is_conflict_free"] is True
    assert result["conflicting_claims"] == []


def test_checks_multiple_claims_independently():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1", "DOC-2-SEG-1"],
        },
        {
            "claim": "Employees must submit reports within 30 days.",
            "citations": ["DOC-3-SEG-1"],
        },
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-3-SEG-1",
            "Employees must submit reports within 30 days.",
        ),
    ]

    result = validate_claim_conflicts(claims, evidence)

    assert result["total_claims"] == 2
    assert result["results"][0]["has_conflict"] is True
    assert result["results"][1]["has_conflict"] is False
    assert len(result["conflicting_claims"]) == 1


def test_duplicate_citations_do_not_duplicate_evidence():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": [
                "DOC-1-SEG-1",
                "DOC-1-SEG-1",
            ],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    result = validate_claim_conflicts(claims, evidence)

    assert result["is_conflict_free"] is True
    assert result["results"][0]["potential_conflict_count"] == 0


def test_empty_claims_returns_not_conflict_free():
    result = validate_claim_conflicts([], [])

    assert result["is_conflict_free"] is False
    assert result["total_claims"] == 0
    assert result["conflicting_claims"] == []


def test_invalid_claim_input_raises_value_error():
    with pytest.raises(ValueError, match="Claims must be a list"):
        validate_claim_conflicts("invalid", [])


def test_invalid_claim_dictionary_raises_value_error():
    with pytest.raises(ValueError, match="Each claim must be a dictionary"):
        validate_claim_conflicts(
            ["invalid"],
            [],
        )
def test_detects_conflicts_across_separate_claims():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1"],
        },
        {
            "claim": "Employees may not work remotely on Fridays.",
            "citations": ["DOC-2-SEG-1"],
        },
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
    ]

    result = validate_claim_conflicts(claims, evidence)

    assert result["is_conflict_free"] is False
    assert result["total_claims"] == 2
    assert result["overall_conflict_count"] == 1
    assert len(result["overall_conflicts"]) == 1