
import re

from backend.app.services.conflict_detector import detect_polarity
from backend.app.services.embedding_service import generate_embeddings
from backend.app.services.semantic_search import cosine_similarity


STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were",
    "to", "of", "in", "on", "for", "and", "or",
    "be", "do", "does", "did", "has", "have",
}

SEMANTIC_SIMILARITY_THRESHOLD = 0.70


def normalize(text: str) -> set[str]:
    words = re.findall(r"\b[a-z0-9]+\b", text.lower())

    return {
        word for word in words
        if word not in STOP_WORDS
    }


def has_polarity_conflict(
    claim: str,
    cited_evidence: list[dict],
) -> bool:
    """
    Detect explicit opposing permission or obligation polarity.

    This is rule-based screening, not semantic entailment.
    """

    claim_category, claim_polarity = detect_polarity(claim)

    if claim_category is None or claim_polarity is None:
        return False

    for evidence in cited_evidence:
        content = evidence.get("content", "")

        evidence_category, evidence_polarity = detect_polarity(
            content
        )

        if (
            evidence_category == claim_category
            and evidence_polarity is not None
            and evidence_polarity != claim_polarity
        ):
            return True

    return False


def calculate_semantic_similarity(
    claim: str,
    cited_evidence: list[dict],
) -> list[float]:
    """
    Calculate similarity between a claim and each cited passage.

    Each evidence passage is evaluated independently.
    """

    if not cited_evidence:
        return []

    evidence_texts = [
        evidence.get("content", "").strip()
        for evidence in cited_evidence
    ]

    if any(not text for text in evidence_texts):
        raise ValueError("Cited evidence contains empty content.")

    embeddings = generate_embeddings(
        [claim.strip()] + evidence_texts
    )

    claim_embedding = embeddings[0]

    return [
        cosine_similarity(claim_embedding, evidence_embedding)
        for evidence_embedding in embeddings[1:]
    ]


def validate_claim_evidence(
    claims: list[dict],
    retrieved_evidence: list[dict],
):
    """
    Validate each claim against only its cited evidence.

    Uses lexical overlap, semantic similarity and
    rule-based polarity screening.

    Semantic similarity is not a guarantee of entailment.
    """

    if not isinstance(claims, list):
        raise ValueError("Claims must be a list.")

    if not isinstance(retrieved_evidence, list):
        raise ValueError("Retrieved evidence must be a list.")

    evidence_by_id = {
        item["evidence_id"]: item
        for item in retrieved_evidence
        if isinstance(item, dict) and isinstance(
            item.get("evidence_id"), str
        )
    }

    results = []

    for item in claims:
        if not isinstance(item, dict):
            raise ValueError("Each claim must be a dictionary.")

        claim = item.get("claim")
        citations = item.get("citations")

        if not isinstance(claim, str) or not claim.strip():
            raise ValueError("Each claim must contain non-empty text.")

        if not isinstance(citations, list) or not all(
            isinstance(citation, str) for citation in citations
        ):
            raise ValueError("Claim citations must be a list of strings.")

        valid_citations = [
            citation for citation in citations
            if citation in evidence_by_id
        ]

        invalid_citations = [
            citation for citation in citations
            if citation not in evidence_by_id
        ]

        claim_terms = normalize(claim)

        cited_evidence = [
            evidence_by_id[citation]
            for citation in valid_citations
        ]

        evidence_terms = set()

        for evidence in cited_evidence:
            evidence_terms.update(
                normalize(evidence.get("content", ""))
            )

        overlap = claim_terms.intersection(evidence_terms)

        support_ratio = (
            len(overlap) / len(claim_terms)
            if claim_terms else 0
        )

        polarity_conflict = has_polarity_conflict(
            claim,
            cited_evidence,
        )

        semantic_scores = []
        embedding_error = False

        if cited_evidence:
            try:
                semantic_scores = calculate_semantic_similarity(
                    claim,
                    cited_evidence,
                )
            except Exception:
                # Fail closed: embedding failures cannot approve claims.
                embedding_error = True

        max_semantic_similarity = (
            max(semantic_scores)
            if semantic_scores else 0.0
        )

        semantic_supported = (
            bool(semantic_scores)
            and max_semantic_similarity
            >= SEMANTIC_SIMILARITY_THRESHOLD
        )

        lexical_supported = support_ratio > 0.6

        is_supported = (
            bool(claim_terms)
            and bool(valid_citations)
            and not invalid_citations
            and not polarity_conflict
            and not embedding_error
            and (
                lexical_supported
                or semantic_supported
            )
        )

        results.append({
            "claim": claim,
            "citations": citations,
            "valid_citations": valid_citations,
            "invalid_citations": invalid_citations,
            "support_ratio": round(support_ratio, 4),
            "semantic_similarity": round(
                max_semantic_similarity, 4
            ),
            "semantic_scores": [
                round(score, 4)
                for score in semantic_scores
            ],
            "semantic_supported": semantic_supported,
            "lexical_supported": lexical_supported,
            "embedding_error": embedding_error,
            "polarity_conflict": polarity_conflict,
            "is_supported": is_supported,
        })

    unsupported_claims = [
        result["claim"]
        for result in results
        if not result["is_supported"]
    ]

    return {
        "is_fully_supported": (
            len(results) > 0 and len(unsupported_claims) == 0
        ),
        "total_claims": len(results),
        "supported_claims": [
            result["claim"]
            for result in results
            if result["is_supported"]
        ],
        "unsupported_claims": unsupported_claims,
        "results": results,
    }
