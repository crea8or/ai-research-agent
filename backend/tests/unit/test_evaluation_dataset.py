import json
from pathlib import Path


def test_evaluation_dataset():

    path = (Path(__file__).parent / "../evaluation/datasets/rag_dataset.json").resolve()

    with path.open(encoding="utf-8") as file:
        records = json.load(file)

    assert len(records) > 0

    for record in records:
        assert record["question"]
        assert record["answer"]
        assert record["contexts"]
        assert record["ground_truth"]
