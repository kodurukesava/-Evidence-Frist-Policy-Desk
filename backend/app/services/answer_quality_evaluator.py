
from backend.app.services.claim_support_validator import (
    validate_claim_support,
)
from backend.app.services.citation_validator import (
    validate_citations,
)


def evaluate_answer_quality(
    answer: dict,
    claims: list[str],
    retrieved_evidence: list[dict],
):
    """
    Evaluate answer quality using claim-support and citation checks.

    This evaluator uses lexical claim matching. It does not guarantee
    semantic entailment or independently resolve contradictory sources.
    """

    if not isinstance(answer, dict):
        raise ValueError("Answer must be a dictionary.")

    if not isinstance(claims, list) or not all(
        isinstance(claim, str) for claim in claims
    ):
        raise ValueError("Claims must be a list of strings.")

    if not isinstance(retrieved_evidence, list):
        raise ValueError("Retrieved evidence must be a list.")

    status = answer.get("status")
    citations = answer.get("citations")

    if status not in {"supported", "insufficient_evidence"}:
        raise ValueError("Invalid answer status.")

    if not isinstance(citations, list) or not all(
        isinstance(item, str) for item in citations
    ):
        raise ValueError("Answer citations must be a list of strings.")

    claim_validation = validate_claim_support(
        claims=claims,
        retrieved_evidence=retrieved_evidence,
    )

    citation_validation = validate_citations(
        answer_citations=citations,
        retrieved_evidence=retrieved_evidence,
    )

    total_claims = claim_validation["total_claims"]
    total_citations = citation_validation["total_citations"]

    claim_support_rate = (
        len(claim_validation["supported_claims"]) / total_claims
        if total_claims
        else None
    )

    unsupported_claim_rate = (
        len(claim_validation["unsupported_claims"]) / total_claims
        if total_claims
        else None
    )

    citation_validity_rate = (
        len(citation_validation["valid_citations"]) / total_citations
        if total_citations
        else None
    )

    if status == "supported":
        status_consistent = (
            total_claims > 0
            and claim_validation["is_fully_supported"]
            and total_citations > 0
            and citation_validation["is_valid"]
        )
    else:
        status_consistent = (
            total_claims == 0
            and total_citations == 0
        )

    return {
        "status": status,
        "total_claims": total_claims,
        "supported_claims": claim_validation["supported_claims"],
        "unsupported_claims": claim_validation["unsupported_claims"],
        "claim_support_rate": claim_support_rate,
        "unsupported_claim_rate": unsupported_claim_rate,
        "total_citations": total_citations,
        "valid_citations": citation_validation["valid_citations"],
        "invalid_citations": citation_validation["invalid_citations"],
        "citation_validity_rate": citation_validity_rate,
        "status_consistent": status_consistent,
        "quality_passed": status_consistent,
    }
