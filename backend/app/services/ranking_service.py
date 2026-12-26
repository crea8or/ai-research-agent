from collections import defaultdict


def reciprocal_rank_fusion(
    result_lists: list[list[dict]],
    k: int = 60,
) -> list[dict]:

    scores = defaultdict(float)
    chunks = {}

    for results in result_lists:
        for rank, result in enumerate(results, start=1):
            chunk = result["chunk"]
            chunk_id = chunk.id

            scores[chunk_id] += 1 / (k + rank)

            chunks[chunk_id] = chunk

    ranked_results = [
        {
            "chunk": chunks[chunk_id],
            "rrf_score": score,
        }
        for chunk_id, score in scores.items()
    ]

    return sorted(
        ranked_results,
        key=lambda item: item["rrf_score"],
        reverse=True,
    )
