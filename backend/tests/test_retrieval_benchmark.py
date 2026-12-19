
from backend.app.services.retrieval_benchmark import (
    BENCHMARK_WORKSPACE_ID,
    RETRIEVAL_BENCHMARK,
)


def test_benchmark_workspace_is_configured():
    assert BENCHMARK_WORKSPACE_ID == 1


def test_benchmark_contains_four_queries():
    assert len(RETRIEVAL_BENCHMARK) == 4


def test_every_benchmark_has_required_fields():
    for item in RETRIEVAL_BENCHMARK:
        assert "id" in item
        assert "query" in item
        assert "expected_evidence_ids" in item

        assert item["query"].strip()
        assert item["expected_evidence_ids"]


def test_benchmark_ids_are_unique():
    ids = [item["id"] for item in RETRIEVAL_BENCHMARK]

    assert len(ids) == len(set(ids))


def test_leave_conflict_includes_both_policies():
    conflict = next(
        item for item in RETRIEVAL_BENCHMARK
        if item["id"] == "leave_carry_forward_conflict"
    )

    assert conflict["expected_evidence_ids"] == {
        "DOC-10-VER-4-SEG-4",
        "DOC-11-VER-5-SEG-5",
    }


def test_attendance_benchmark_uses_canonical_evidence():
    attendance = next(
        item for item in RETRIEVAL_BENCHMARK
        if item["id"] == "attendance_policy"
    )

    assert attendance["expected_evidence_ids"] == {
        "DOC-7-VER-1-SEG-1"
    }
