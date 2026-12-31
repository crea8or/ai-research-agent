"""
Tests for the evaluation dataset validation and structure.

These tests ensure the evaluation dataset is valid and can be processed
by the Ragas evaluation framework.
"""


class TestEvaluationDataset:
    """Test evaluation dataset structure and validity."""

    def test_dataset_has_required_fields(self):
        """Each dataset item must have question, reference, and reference_contexts."""
        from tests.evaluation.datasets import rag_dataset

        dataset = rag_dataset.rag_dataset
        for item in dataset:
            assert "question" in item, f"Missing question in item: {item}"
            assert "reference" in item, f"Missing reference in item: {item}"
            assert "reference_contexts" in item, (
                f"Missing reference_contexts in item: {item}"
            )

    def test_question_is_not_empty(self):
        """Question should not be empty or whitespace-only."""
        from tests.evaluation.datasets import rag_dataset

        dataset = rag_dataset.rag_dataset
        for item in dataset:
            assert item["question"].strip(), f"Empty question found: {item}"

    def test_reference_is_not_empty(self):
        """Reference answer should not be empty or whitespace-only."""
        from tests.evaluation.datasets import rag_dataset

        dataset = rag_dataset.rag_dataset
        for item in dataset:
            assert item["reference"].strip(), f"Empty reference found: {item}"

    def test_reference_contexts_is_list(self):
        """Reference contexts should be a list."""
        from tests.evaluation.datasets import rag_dataset

        dataset = rag_dataset.rag_dataset
        for item in dataset:
            ctx_type = type(item["reference_contexts"]).__name__
            assert isinstance(item["reference_contexts"], list), (
                f"reference_contexts should be a list, got {ctx_type}"
            )

    def test_reference_contexts_not_empty(self):
        """Reference contexts list should not be empty."""
        from tests.evaluation.datasets import rag_dataset

        dataset = rag_dataset.rag_dataset
        for item in dataset:
            assert len(item["reference_contexts"]) > 0, (
                f"reference_contexts should not be empty: {item}"
            )

    def test_all_questions_are_unique(self):
        """All questions in the dataset should be unique."""
        from tests.evaluation.datasets import rag_dataset

        dataset = rag_dataset.rag_dataset
        questions = [item["question"] for item in dataset]
        assert len(questions) == len(set(questions)), (
            "Duplicate questions found in dataset"
        )

    def test_dataset_has_minimum_examples(self):
        """Dataset should have at least 20 question/reference examples."""
        from tests.evaluation.datasets import rag_dataset

        dataset = rag_dataset.rag_dataset
        assert len(dataset) >= 20, (
            f"Dataset should have at least 20 examples, got {len(dataset)}"
        )


class TestDatasetImports:
    """Test that dataset can be imported and used."""

    def test_rag_dataset_importable(self):
        """The rag_dataset.json should be importable."""
        from tests.evaluation.datasets import rag_dataset

        # rag_dataset is a module, access the data via rag_dataset.rag_dataset
        assert hasattr(rag_dataset, "rag_dataset")
        dataset = rag_dataset.rag_dataset
        assert dataset is not None
        assert len(dataset) > 0
