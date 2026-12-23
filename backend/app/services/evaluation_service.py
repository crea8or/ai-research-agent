from datasets import Dataset
from ragas import evaluate
from ragas.metrics import (
    Faithfulness,
    LLMContextPrecisionWithReference,
    LLMContextRecall,
    ResponseRelevancy,
)


def evaluate_rag_dataset(
    records: list[dict],
    llm,
    embeddings,
):

    dataset = Dataset.from_list(records)

    metrics = [
        Faithfulness(llm=llm),
        ResponseRelevancy(llm=llm, embeddings=embeddings),
        LLMContextPrecisionWithReference(llm=llm),
        LLMContextRecall(llm=llm),
    ]

    result = evaluate(
        dataset=dataset,
        metrics=metrics,
    )

    return result
