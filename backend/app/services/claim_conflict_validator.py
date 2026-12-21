from backend.app.services.conflict_detector import detect_conflicts


def validate_claim_conflicts(
    claims: list[dict],
    retrieved_evidence: list[dict],
):
    """
    Detect potential conflicts among all evidence cited
    across generated claims.

    Uncited retrieved evidence is ignored.

    Conflict detection is rule-based and does not guarantee
    semantic contradiction detection.
    """

    if not isinstance(claims, list):
        raise ValueError("Claims must be a list.")

    if not isinstance(retrieved_evidence, list):
        raise ValueError("Retrieved evidence must be a list.")

    evidence_by_id = {
        item["evidence_id"]: item
        for item in retrieved_evidence
        if isinstance(item, dict)
        and isinstance(item.get("evidence_id"), str)
    }

    results = []
    all_cited_ids = []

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

        unique_citations = list(dict.fromkeys(citations))

        cited_evidence = [
            evidence_by_id[citation]
            for citation in unique_citations
            if citation in evidence_by_id
        ]

        all_cited_ids.extend(unique_citations)

        claim_conflicts = detect_conflicts(cited_evidence)

        results.append({
            "claim": claim,
            "citations": citations,
            "potential_conflict_count": (
                claim_conflicts["potential_conflict_count"]
            ),
            "has_conflict": (
                claim_conflicts["potential_conflict_count"] > 0
            ),
            "conflicts": claim_conflicts["conflicts"],
            "is_conflict_free": (
                claim_conflicts["potential_conflict_count"] == 0
            ),
        })

    # Check conflicts across citations from all claims.
    unique_all_cited_ids = list(dict.fromkeys(all_cited_ids))

    all_cited_evidence = [
        evidence_by_id[citation]
        for citation in unique_all_cited_ids
        if citation in evidence_by_id
    ]

    overall_conflicts = detect_conflicts(all_cited_evidence)

    conflicting_claims = [
        result["claim"]
        for result in results
        if result["has_conflict"]
    ]

    return {
        "is_conflict_free": (
            len(results) > 0
            and overall_conflicts["potential_conflict_count"] == 0
        ),
        "total_claims": len(results),
        "conflicting_claims": conflicting_claims,
        "overall_conflict_count": (
            overall_conflicts["potential_conflict_count"]
        ),
        "overall_conflicts": overall_conflicts["conflicts"],
        "results": results,
    }