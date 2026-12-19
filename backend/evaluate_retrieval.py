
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
    """Calculate average retrieval metrics."""

    precision_scores = []
    recall_scores = []
    reciprocal_rank_scores = []

    for ranking, relevant in zip(rankings, relevant_sets):
        precision_scores.append(
            precision_at_k(ranking, relevant, K)
        )
        recall_scores.append(
            recall_at_k(ranking, relevant, K)
        )
        reciprocal_rank_scores.append(
            reciprocal_rank(ranking, relevant)
        )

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

    try:
        print("\n========== DAY 27 RETRIEVAL BENCHMARK ==========")
        print(f"Workspace ID: {BENCHMARK_WORKSPACE_ID}")
        print(f"Queries: {len(RETRIEVAL_BENCHMARK)}")
        print(f"Evaluation cutoff: {K}")

        for benchmark in RETRIEVAL_BENCHMARK:
            query = benchmark["query"]
            relevant = benchmark["expected_evidence_ids"]

            relevant_sets.append(relevant)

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
                    build_evidence_id(item)
                    for item in keyword_results
                ],
                "Semantic": [
                    build_evidence_id(item)
                    for item in semantic_results
                ],
                "Hybrid": [
                    item["evidence_id"]
                    for item in hybrid_results
                ],
            }

            for method_name, ranking in result_groups.items():
                methods[method_name].append(ranking)

                print(f"\n{method_name} results:")
                for rank, evidence_id in enumerate(ranking, start=1):
                    print(f"  {rank}. {evidence_id}")

        print("\n\n========== AVERAGE RESULTS ==========")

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

    finally:
        db.close()

if __name__ == "__main__":
    run_benchmark()