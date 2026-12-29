"""
Retrieval experiments configuration and utilities.

Compares retrieval parameter configurations for hybrid retrieval and reranking.

Parameters tested:
- Vector candidates: 10, 20, 40
- Keyword candidates: 10, 20, 40
- RRF constant: 60
- Final reranked chunks: 3, 5, 10
- Chunk size: 500, 1000, 1500 characters
- Chunk overlap: 50, 100, 150 characters
"""

from app.services.chunking_service import create_chunks

# Experiment parameters from Day 20
VECTOR_CANDIDATES = [10, 20, 40]
KEYWORD_CANDIDATES = [10, 20, 40]
RRF_CONSTANT = 60
FINAL_RERANKED_CHUNKS = [3, 5, 10]
CHUNK_SIZES = [500, 1000, 1500]
CHUNK_OVERLAPS = [50, 100, 150]

# Evaluation metrics to track
METRICS = [
    "context_precision",
    "context_recall",
    "relevant_in_top_5",
    "retrieval_latency",
    "chunks_generated",
]


def get_experiment_matrix() -> list[dict]:
    """Get the full experiment parameter matrix."""
    experiments = []
    for chunk_size in CHUNK_SIZES:
        for chunk_overlap in CHUNK_OVERLAPS:
            for vector_cand in VECTOR_CANDIDATES:
                for keyword_cand in KEYWORD_CANDIDATES:
                    for reranked_chunks in FINAL_RERANKED_CHUNKS:
                        experiments.append(
                            {
                                "chunk_size": chunk_size,
                                "chunk_overlap": chunk_overlap,
                                "vector_candidates": vector_cand,
                                "keyword_candidates": keyword_cand,
                                "rrf_constant": RRF_CONSTANT,
                                "final_reranked_chunks": reranked_chunks,
                            }
                        )
    return experiments


def run_retrieval_experiment(
    query: str,
    documents: list[str],
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    vector_candidates: int = 20,
    keyword_candidates: int = 20,
    rrf_constant: int = 60,
    final_reranked_chunks: int = 5,
) -> dict:
    """Run a single retrieval experiment with the given parameters."""
    # Create chunks from documents
    all_chunks = []
    for doc in documents:
        paragraphs = doc.split("\n\n") if "\n\n" in doc else [doc]
        chunks = create_chunks(
            paragraphs,
            chunk_size=chunk_size,
            overlap=chunk_overlap,
            min_chunk_size=100,
        )
        all_chunks.extend(chunks)

    return {
        "query": query,
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "vector_candidates": vector_candidates,
        "keyword_candidates": keyword_candidates,
        "rrf_constant": rrf_constant,
        "final_reranked_chunks": final_reranked_chunks,
        "total_chunks": len(all_chunks),
        "metrics": {metric: None for metric in METRICS},
    }


def compare_experiments(
    queries: list[str],
    documents: list[str],
    parameter_sets: list[dict] | None = None,
) -> dict:
    """Compare multiple retrieval experiment parameter sets."""
    if parameter_sets is None:
        parameter_sets = get_experiment_matrix()

    results = {}
    for params in parameter_sets:
        experiment_key = (
            f"cs{params['chunk_size']}_"
            f"co{params['chunk_overlap']}_"
            f"vc{params['vector_candidates']}_"
            f"kc{params['keyword_candidates']}_"
            f"rc{params['final_reranked_chunks']}"
        )
        results[experiment_key] = []

        for query in queries:
            result = run_retrieval_experiment(
                query=query,
                documents=documents,
                **params,
            )
            results[experiment_key].append(result)

    return results


if __name__ == "__main__":
    # Quick test
    sample_docs = [
        "AI transforms industries. ML enables systems to learn from data.",
        "Python is popular for data science.",
    ]

    sample_queries = [
        "What is AI?",
        "Tell me about Python.",
    ]

    results = compare_experiments(sample_queries, sample_docs)
    for key, experiment_results in results.items():
        print(f"Experiment {key}: {len(experiment_results)} query runs")
        for r in experiment_results[:1]:
            q = r["query"]
            print(f"  Query: {q[:30]}...")
            print(f"  Chunks: {r['total_chunks']}")
            print(f"  Metrics: {list(r['metrics'].keys())}")
