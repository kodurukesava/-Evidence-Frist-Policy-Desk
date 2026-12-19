
import pytest

from backend.app.services.retrieval_evaluator import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    mean_reciprocal_rank,
)


def test_precision_at_k():
    retrieved = ["A", "B", "C", "D", "E"]
    relevant = {"A", "C", "F"}

    assert precision_at_k(retrieved, relevant, k=5) == 0.4


def test_recall_at_k():
    retrieved = ["A", "B", "C", "D", "E"]
    relevant = {"A", "C", "F"}

    assert recall_at_k(retrieved, relevant, k=5) == pytest.approx(2 / 3)


def test_reciprocal_rank_first_result():
    retrieved = ["A", "B", "C"]
    relevant = {"A"}

    assert reciprocal_rank(retrieved, relevant) == 1.0


def test_reciprocal_rank_second_result():
    retrieved = ["A", "B", "C"]
    relevant = {"B"}

    assert reciprocal_rank(retrieved, relevant) == 0.5


def test_reciprocal_rank_no_relevant_result():
    retrieved = ["A", "B", "C"]
    relevant = {"D"}

    assert reciprocal_rank(retrieved, relevant) == 0.0


def test_mean_reciprocal_rank():
    rankings = [
        ["A", "B", "C"],
        ["D", "E", "F"],
        ["G", "H", "I"],
    ]

    relevant_sets = [
        {"A"},
        {"E"},
        {"J"},
    ]

    expected = (1.0 + 0.5 + 0.0) / 3

    assert mean_reciprocal_rank(
        rankings,
        relevant_sets
    ) == pytest.approx(expected)


def test_empty_rankings():
    assert mean_reciprocal_rank([], []) == 0.0


def test_invalid_k():
    with pytest.raises(ValueError):
        precision_at_k(["A"], {"A"}, k=0)

    with pytest.raises(ValueError):
        recall_at_k(["A"], {"A"}, k=0)


def test_mismatched_query_counts():
    with pytest.raises(ValueError):
        mean_reciprocal_rank(
            [["A", "B"]],
            []
        )
