
def precision_at_k(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int = 5,
) -> float:
    """Calculate Precision@K using unique retrieved evidence IDs."""

    if k <= 0:
        raise ValueError("k must be greater than zero.")

    if not relevant_ids:
        return 0.0

    top_k = retrieved_ids[:k]
    relevant_retrieved = len(
        set(top_k) & relevant_ids
    )

    return relevant_retrieved / k


def recall_at_k(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int = 5,
) -> float:
    """Calculate Recall@K."""

    if k <= 0:
        raise ValueError("k must be greater than zero.")

    if not relevant_ids:
        return 0.0

    relevant_retrieved = len(
        set(retrieved_ids[:k]) & relevant_ids
    )

    return relevant_retrieved / len(relevant_ids)


def reciprocal_rank(
    retrieved_ids: list[str],
    relevant_ids: set[str],
) -> float:
    """Return the reciprocal rank of the first relevant result."""

    if not relevant_ids:
        return 0.0

    for rank, evidence_id in enumerate(retrieved_ids, start=1):
        if evidence_id in relevant_ids:
            return 1.0 / rank

    return 0.0


def mean_reciprocal_rank(
    rankings: list[list[str]],
    relevant_sets: list[set[str]],
) -> float:
    """Calculate Mean Reciprocal Rank across multiple queries."""

    if len(rankings) != len(relevant_sets):
        raise ValueError(
            "Each ranking must have a corresponding relevant ID set."
        )

    if not rankings:
        return 0.0

    scores = [
        reciprocal_rank(ranking, relevant)
        for ranking, relevant in zip(rankings, relevant_sets)
    ]

    return sum(scores) / len(scores)
