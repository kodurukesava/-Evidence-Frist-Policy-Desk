
"""
Day 27: Hybrid Retrieval Benchmark Dataset.

Expected evidence IDs are taken from actual workspace 1 documents.
Both sides of the leave-policy conflict are treated as relevant
when the query asks about the carry-forward policy.
"""

BENCHMARK_WORKSPACE_ID = 1

RETRIEVAL_BENCHMARK = [
    {
        "id": "attendance_policy",
        "query": "What must employees do when taking leave?",
        "expected_evidence_ids": {
            "DOC-7-VER-1-SEG-1"
        },
    },
    {
        "id": "unique_keyword",
        "query": "QuantumPolicyMarker2026",
        "expected_evidence_ids": {
            "DOC-9-VER-3-SEG-3"
        },
    },
    {
        "id": "leave_carry_forward_conflict",
        "query": "What is the unused leave carry forward policy?",
        "expected_evidence_ids": {
            "DOC-10-VER-4-SEG-4",
            "DOC-11-VER-5-SEG-5",
        },
    },
    {
        "id": "leave_expiry",
        "query": "When do unused leave days expire?",
        "expected_evidence_ids": {
            "DOC-11-VER-5-SEG-5"
        },
    },
]