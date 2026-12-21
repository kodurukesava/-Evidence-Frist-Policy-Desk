
from backend.app.database import SessionLocal

from backend.app.services.document_search import search_document_segments
from backend.app.services.semantic_search import search_semantic_segments
from backend.app.services.evidence_retriever import (
    prepare_search_query,
    retrieve_evidence,
)
from backend.app.services.retrieval_evaluator import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from backend.app.services.retrieval_benchmark import (
    BENCHMARK_WORKSPACE_ID,
    RETRIEVAL_BENCHMARK,
)

K = 5


def build_evidence_id(result):
    """Build the canonical evidence ID from a retrieval result."""
    return (
        f"DOC-{result['document_id']}"
        f"-VER-{result['version_id']}"
        f"-SEG-{result['segment_id']}"
    )


def evaluate_method(method_name, rankings, relevant_sets):
    """Calculate average retrieval metrics for supported queries."""
    precision_scores = []
    recall_scores = []
    reciprocal_rank_scores = []

    for ranking, relevant in zip(rankings, relevant_sets):
        precision_scores.append(precision_at_k(ranking, relevant, K))
        recall_scores.append(recall_at_k(ranking, relevant, K))
        reciprocal_rank_scores.append(reciprocal_rank(ranking, relevant))

    count = len(rankings)

    if count == 0:
        return {}

    return {
        "method": method_name,
        "precision_at_5": sum(precision_scores) / count,
        "recall_at_5": sum(recall_scores) / count,
        "mrr": sum(reciprocal_rank_scores) / count,
    }


def run_benchmark():
    db = SessionLocal()

    methods = {
        "Keyword": [],
        "Semantic": [],
        "Hybrid": [],
    }

    relevant_sets = []
    unsupported_results = []

    try:
        print("\n========== DAY 28 RETRIEVAL BENCHMARK ==========")
        print(f"Workspace ID: {BENCHMARK_WORKSPACE_ID}")
        print(f"Total queries: {len(RETRIEVAL_BENCHMARK)}")
        print(f"Evaluation cutoff: {K}")

        for benchmark in RETRIEVAL_BENCHMARK:
            query = benchmark["query"]
            relevant = benchmark["expected_evidence_ids"]

            print(f"\n\nQuery: {query}")
            print(f"Expected evidence: {sorted(relevant)}")

            keyword_results = search_document_segments(
                db=db,
                workspace_id=BENCHMARK_WORKSPACE_ID,
                query=prepare_search_query(query),
                limit=K,
            )

            semantic_results = search_semantic_segments(
                db=db,
                workspace_id=BENCHMARK_WORKSPACE_ID,
                query=query,
                limit=K,
            )

            hybrid_results = retrieve_evidence(
                db=db,
                workspace_id=BENCHMARK_WORKSPACE_ID,
                query=query,
                limit=K,
            )

            result_groups = {
                "Keyword": [
                    build_evidence_id(item) for item in keyword_results
                ],
                "Semantic": [
                    build_evidence_id(item) for item in semantic_results
                ],
                "Hybrid": [
                    item["evidence_id"] for item in hybrid_results
                ],
            }

            if not relevant:
                print("\nUNSUPPORTED QUERY CHECK")
                print(
                    "Expected status:",
                    benchmark.get(
                        "expected_status",
                        "insufficient_evidence",
                    ),
                )

                for method_name, ranking in result_groups.items():
                    unsupported_results.append(
                        (benchmark["id"], method_name, ranking)
                    )

                    print(f"\n{method_name}: {len(ranking)} results")
                    for rank, evidence_id in enumerate(ranking, start=1):
                        print(f"  {rank}. {evidence_id}")

                continue

            relevant_sets.append(relevant)

            for method_name, ranking in result_groups.items():
                methods[method_name].append(ranking)

                print(f"\n{method_name} results:")
                for rank, evidence_id in enumerate(ranking, start=1):
                    print(f"  {rank}. {evidence_id}")

        print("\n\n========== SUPPORTED QUERY AVERAGES ==========")
        print(f"Queries included: {len(relevant_sets)}")

        for method_name, rankings in methods.items():
            metrics = evaluate_method(
                method_name,
                rankings,
                relevant_sets,
            )

            print(f"\n{method_name}")
            print(f"Precision@5: {metrics['precision_at_5']:.4f}")
            print(f"Recall@5:    {metrics['recall_at_5']:.4f}")
            print(f"MRR:         {metrics['mrr']:.4f}")

        print("\n\n========== UNSUPPORTED QUERY SUMMARY ==========")

        for query_id, method_name, ranking in unsupported_results:
            print(
                f"{query_id} | {method_name} | "
                f"Retrieved results: {len(ranking)}"
            )

        print(
            "\nNote: Retrieved results do not automatically mean "
            "the answer is supported. Answer status must be checked "
            "separately by the answer generator."
        )

    finally:
        db.close()


if __name__ == "__main__":
    run_benchmark()
