
import pytest

from backend.app.services.answer_quality_evaluator import (
    evaluate_answer_quality,
)


@pytest.fixture
def evidence():
    return [
        {
            "evidence_id": "DOC-7-VER-1-SEG-1",
            "document_name": "attendance_policy.txt",
            "section_title": "Attendance",
            "content": (
                "Employees must arrive at work on time "
                "and inform their manager when taking leave."
            ),
        }
    ]


def test_supported_answer_passes_quality_check(evidence):
    answer = {
        "status": "supported",
        "citations": ["DOC-7-VER-1-SEG-1"],
    }

    claims = [
        "Employees arrive at work on time."
    ]

    result = evaluate_answer_quality(
        answer,
        claims,
        evidence,
    )

    assert result["quality_passed"] is True
    assert result["status_consistent"] is True
    assert result["claim_support_rate"] == 1.0
    assert result["unsupported_claim_rate"] == 0.0
    assert result["citation_validity_rate"] == 1.0


def test_unsupported_claim_fails_quality_check(evidence):
    answer = {
        "status": "supported",
        "citations": ["DOC-7-VER-1-SEG-1"],
    }

    claims = [
        "Employees receive free international travel."
    ]

    result = evaluate_answer_quality(
        answer,
        claims,
        evidence,
    )

    assert result["quality_passed"] is False
    assert result["unsupported_claim_rate"] == 1.0
    assert len(result["unsupported_claims"]) == 1


def test_invalid_citation_fails_quality_check(evidence):
    answer = {
        "status": "supported",
        "citations": ["DOC-99-VER-1-SEG-1"],
    }

    claims = [
        "Employees arrive at work on time."
    ]

    result = evaluate_answer_quality(
        answer,
        claims,
        evidence,
    )

    assert result["quality_passed"] is False
    assert result["citation_validity_rate"] == 0.0
    assert len(result["invalid_citations"]) == 1


def test_insufficient_evidence_answer_passes_when_no_claims():
    answer = {
        "status": "insufficient_evidence",
        "citations": [],
    }

    result = evaluate_answer_quality(
        answer,
        [],
        [],
    )

    assert result["quality_passed"] is True
    assert result["status_consistent"] is True
    assert result["claim_support_rate"] is None
    assert result["citation_validity_rate"] is None


def test_insufficient_evidence_with_claims_fails(evidence):
    answer = {
        "status": "insufficient_evidence",
        "citations": [],
    }

    claims = [
        "Employees arrive at work on time."
    ]

    result = evaluate_answer_quality(
        answer,
        claims,
        evidence,
    )

    assert result["quality_passed"] is False


def test_invalid_answer_status_raises_error(evidence):
    answer = {
        "status": "unknown",
        "citations": [],
    }

    with pytest.raises(ValueError, match="Invalid answer status"):
        evaluate_answer_quality(answer, [], evidence)


def test_invalid_claim_input_raises_error(evidence):
    answer = {
        "status": "supported",
        "citations": ["DOC-7-VER-1-SEG-1"],
    }

    with pytest.raises(ValueError, match="Claims must be a list"):
        evaluate_answer_quality(answer, "not a list", evidence)
