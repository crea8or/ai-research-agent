import json
from pathlib import Path

from app.services.evaluation_service import evaluate_rag_dataset


def load_dataset():
    path = (
        Path(__file__).parent.parent
        / "tests/evaluation/datasets/rag_dataset.json"
    )

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def main():

    records = load_dataset()

    # Initialize local Ragas LLM and embedding adapters here.
    # Connect them to your existing local Ollama models.

    llm = create_local_evaluation_llm()
    embeddings = create_local_evaluation_embeddings()

    results = evaluate_rag_dataset(
        records=records,
        llm=llm,
        embeddings=embeddings,
    )

    print(results)


if __name__ == "__main__":
    main()