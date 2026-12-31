from openai import OpenAI
from ragas.llms import llm_factory


def create_evaluator():
    client = OpenAI(
        api_key="ollama",
        base_url="http://localhost:11434/v1",
    )

    return llm_factory(
        "llama3.2:1b",
        provider="openai",
        client=client,
    )
