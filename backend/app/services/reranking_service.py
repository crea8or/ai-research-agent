from sentence_transformers import CrossEncoder


class RerankingService:
    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-base",
    ):
        self.model = CrossEncoder(model_name)

    def rerank(
        self,
        query: str,
        candidates: list[dict],
        top_k: int = 5,
    ) -> list[dict]:

        if not candidates:
            return []

        pairs = [
            (
                query,
                item["chunk"].content,
            )
            for item in candidates
        ]

        scores = self.model.predict(pairs)

        ranked = []

        for item, score in zip(candidates, scores):
            ranked.append(
                {
                    **item,
                    "rerank_score": float(score),
                }
            )

        return sorted(
            ranked,
            key=lambda item: item["rerank_score"],
            reverse=True,
        )[:top_k]
