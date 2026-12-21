
"""
Day 28: Expanded Hybrid Retrieval Benchmark Dataset.

Expected evidence IDs are based on actual workspace 1 documents.
The dataset includes paraphrased queries and insufficient-evidence cases.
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
    {
        "id": "attendance_paraphrase",
        "query": "What should staff do if they need time off?",
        "expected_evidence_ids": {
            "DOC-7-VER-1-SEG-1"
        },
    },
    {
        "id": "leave_expiry_paraphrase",
        "query": "What happens to unused vacation days at year end?",
        "expected_evidence_ids": {
            "DOC-11-VER-5-SEG-5"
        },
    },
    {
        "id": "leave_conflict_paraphrase",
        "query": "Can unused annual leave be saved for the following year?",
        "expected_evidence_ids": {
            "DOC-10-VER-4-SEG-4",
            "DOC-11-VER-5-SEG-5",
        },
    },
    {
        "id": "unsupported_remote_work",
        "query": "What is the company's remote work reimbursement policy?",
        "expected_evidence_ids": set(),
        "expected_status": "insufficient_evidence",
    },
]
