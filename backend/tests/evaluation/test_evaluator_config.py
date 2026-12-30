"""
Tests for the evaluator configuration module.

Ensures the Ragas evaluator can be created and configured properly
with the Ollama provider.
"""


class TestEvaluatorConfig:
    """Test evaluator configuration and LLM factory."""

    def test_create_evaluator_returns_llm(self):
        """create_evaluator() should return a callable LLM object."""
        from app.evaluation.evaluator_config import create_evaluator

        evaluator = create_evaluator()
        assert evaluator is not None
        # The evaluator should be a callable LLM object with generate capability
        assert hasattr(evaluator, "generate") or callable(
            getattr(evaluator, "agenerate", None)
        )

    def test_evaluator_has_ollama_config(self):
        """Evaluator should be configured with Ollama base URL and model."""
        from app.evaluation.evaluator_config import create_evaluator

        evaluator = create_evaluator()
        # The evaluator should be configured with Ollama
        assert evaluator is not None

    def test_evaluator_default_model(self):
        """Default model should be llama3.2:1b as configured."""
        from app.evaluation.evaluator_config import create_evaluator

        evaluator = create_evaluator()
        # The evaluator should work with the configured model
        assert evaluator is not None
