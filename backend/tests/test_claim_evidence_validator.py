
import pytest

from backend.app.services.claim_evidence_validator import (
    validate_claim_evidence,
)


def make_evidence(evidence_id, content):
    return {
        "evidence_id": evidence_id,
        "content": content,
    }


def test_claim_is_supported_by_its_cited_evidence():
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
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is True
    assert result["total_claims"] == 1
    assert result["supported_claims"] == [
        "Employees may work remotely on Fridays."
    ]


def test_unrelated_cited_evidence_does_not_support_claim():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must submit expense reports within 30 days.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert len(result["unsupported_claims"]) == 1


def test_invalid_citation_is_rejected():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-INVALID"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["invalid_citations"] == [
        "DOC-INVALID"
    ]


def test_claim_without_citations_is_unsupported():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": [],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["unsupported_claims"] == [
        "Employees may work remotely on Fridays."
    ]


def test_claim_can_use_multiple_cited_evidence_passages():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1", "DOC-2-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Remote work is permitted on Fridays.",
        ),
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is True
    assert result["results"][0]["valid_citations"] == [
        "DOC-1-SEG-1",
        "DOC-2-SEG-1",
    ]


def test_uncited_evidence_cannot_support_a_claim():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must submit expense reports.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False


def test_invalid_claim_input_raises_value_error():
    with pytest.raises(ValueError, match="Each claim must be a dictionary"):
        validate_claim_evidence(
            claims=["Invalid claim"],
            retrieved_evidence=[],
        )


def test_opposite_negation_does_not_support_claim():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may not work remotely on Fridays.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["is_supported"] is False


def test_opposite_obligation_does_not_support_claim():
    claims = [
        {
            "claim": "Employees must submit reports.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must not submit reports.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["polarity_conflict"] is True


def test_negative_claim_is_not_supported_by_positive_permission():
    claims = [
        {
            "claim": "Employees may not work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["polarity_conflict"] is True


def test_neutral_claim_does_not_trigger_polarity_conflict():
    claims = [
        {
            "claim": "The office is located in Chennai.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "The office is located in Chennai.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is True
    assert result["results"][0]["polarity_conflict"] is False


def test_shared_keywords_without_matching_fact_are_not_enough():
    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may discuss remote work policies "
            "during Friday meetings.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["is_supported"] is False


# Day 35: Semantic verification tests


def test_semantic_paraphrase_can_support_claim(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    monkeypatch.setattr(
        validator,
        "cosine_similarity",
        lambda first, second: 0.75,
    )

    claims = [
        {
            "claim": "Staff are permitted to work from home every Friday.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Remote work is allowed on Fridays for employees.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is True
    assert result["results"][0]["semantic_supported"] is True
    assert result["results"][0]["is_supported"] is True


def test_low_semantic_similarity_does_not_approve_claim(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    monkeypatch.setattr(
        validator,
        "cosine_similarity",
        lambda first, second: 0.50,
    )

    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must submit expense reports.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["semantic_supported"] is False
    assert result["results"][0]["is_supported"] is False


def test_embedding_failure_rejects_claim(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    def failing_embeddings(texts):
        raise RuntimeError("Embedding service unavailable")

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        failing_embeddings,
    )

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
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["embedding_error"] is True
    assert result["results"][0]["is_supported"] is False


def test_semantic_scores_are_calculated_per_evidence_passage(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    scores = iter([0.72, 0.85])

    monkeypatch.setattr(
        validator,
        "cosine_similarity",
        lambda first, second: next(scores),
    )

    claims = [
        {
            "claim": "Employees may work remotely on Fridays.",
            "citations": ["DOC-1-SEG-1", "DOC-2-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Remote work is permitted on Fridays.",
        ),
    ]

    result = validate_claim_evidence(claims, evidence)

    claim_result = result["results"][0]

    assert result["is_fully_supported"] is True
    assert claim_result["semantic_scores"] == [0.72, 0.85]
    assert claim_result["semantic_similarity"] == 0.85


def test_semantic_similarity_below_threshold_is_not_supported(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    monkeypatch.setattr(
        validator,
        "cosine_similarity",
        lambda first, second: 0.69,
    )

    claims = [
        {
            "claim": "Staff are permitted to work from home every Friday.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Remote work is allowed on Fridays for employees.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["semantic_supported"] is False
    assert result["results"][0]["is_supported"] is False
# Day 36: Adversarial factual consistency tests


def test_numeric_mismatch_rejects_high_similarity_claim(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    monkeypatch.setattr(
        validator,
        "cosine_similarity",
        lambda first, second: 0.90,
    )

    claims = [
        {
            "claim": "Employees may carry forward 15 leave days.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may carry forward 10 leave days.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["is_supported"] is False


def test_date_mismatch_rejects_high_similarity_claim(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    monkeypatch.setattr(
        validator,
        "cosine_similarity",
        lambda first, second: 0.90,
    )

    claims = [
        {
            "claim": "Applications close on 30 June 2026.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Applications close on 31 July 2026.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["is_supported"] is False


def test_percentage_mismatch_rejects_high_similarity_claim(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    monkeypatch.setattr(
        validator,
        "cosine_similarity",
        lambda first, second: 0.90,
    )

    claims = [
        {
            "claim": "Employees receive an 80 percent reimbursement.",
            "citations": ["DOC-1-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees receive a 90 percent reimbursement.",
        )
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["is_supported"] is False


def test_conflicting_cited_passage_blocks_claim(monkeypatch):
    from backend.app.services import claim_evidence_validator as validator

    monkeypatch.setattr(
        validator,
        "generate_embeddings",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    monkeypatch.setattr(
        validator,
        "cosine_similarity",
        lambda first, second: 0.90,
    )

    claims = [
        {
            "claim": "Employees may carry forward 15 leave days.",
            "citations": ["DOC-1-SEG-1", "DOC-2-SEG-1"],
        }
    ]

    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may carry forward 15 leave days.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may carry forward 10 leave days.",
        ),
    ]

    result = validate_claim_evidence(claims, evidence)

    assert result["is_fully_supported"] is False
    assert result["results"][0]["is_supported"] is False
