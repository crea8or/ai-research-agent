"""
Chunking experiments configuration and utilities.

Compares different chunking strategies:
1. Fixed-size chunking (original approach)
2. Paragraph-aware chunking (new approach)
3. Document-aware chunking (with section awareness)
"""

from app.config import get_settings
from app.services.chunking_service import (
    create_chunks,
    split_text,
)

# Experiment configuration
CHUNKING_CONFIGS = {
    "fixed_size": {
        "function": split_text,
        "params": {
            "chunk_size": get_settings().chunk_size,
            "overlap": get_settings().chunk_overlap,
        },
        "description": "Fixed-size character-based chunking",
    },
    "paragraph_aware": {
        "function": create_chunks,
        "params": {
            "chunk_size": get_settings().chunk_size,
            "overlap": get_settings().chunk_overlap,
            "min_chunk_size": get_settings().min_chunk_size,
        },
        "description": "Paragraph-aware chunking with sentence boundaries",
    },
    "document_aware": {
        "function": create_chunks,
        "params": {
            "chunk_size": get_settings().chunk_size,
            "overlap": get_settings().chunk_overlap,
            "min_chunk_size": get_settings().min_chunk_size,
        },
        "description": "Document-aware chunking with section tracking",
    },
}

DEFAULT_CHUNK_SIZE = get_settings().chunk_size
DEFAULT_CHUNK_OVERLAP = get_settings().chunk_overlap
DEFAULT_MIN_CHUNK_SIZE = get_settings().min_chunk_size


def run_chunking_experiment(text: str, config_name: str = "paragraph_aware") -> dict:
    """Run a chunking experiment on the given text using the specified configuration."""
    config = CHUNKING_CONFIGS[config_name]
    chunks = config["function"](
        text,
        **config["params"],
    )

    return {
        "config": config_name,
        "chunk_count": len(chunks),
        "avg_chunk_size": sum(len(c) for c in chunks) / len(chunks) if chunks else 0,
        "min_chunk_size": min(len(c) for c in chunks) if chunks else 0,
        "max_chunk_size": max(len(c) for c in chunks) if chunks else 0,
        "chunks": chunks,
        "description": config["description"],
    }


def compare_configs(texts: list[str]) -> dict:
    """Compare all chunking configurations across multiple texts."""
    results = {}
    for text in texts:
        text_results = {}
        for config_name in CHUNKING_CONFIGS:
            result = run_chunking_experiment(text, config_name)
            text_results[config_name] = result
        results[text] = text_results
    return results


if __name__ == "__main__":
    # Quick test
    test_text = """
    First paragraph with some content here. This has multiple sentences.
    
    Second paragraph with different content to demonstrate the splitting.
    
    Third paragraph is even longer and contains more text to show how the 
    paragraph-aware chunking works across multiple paragraphs.
    """

    comparison = compare_configs([test_text])
    for text, results in comparison.items():
        print(f"Text: {text[:50]}...")
        for config_name, result in results.items():
            print(
                f"  {config_name}: {result['chunk_count']} chunks, "
                f"avg size={result['avg_chunk_size']:.1f}, "
                f"range={result['min_chunk_size']}-{result['max_chunk_size']}"
            )
