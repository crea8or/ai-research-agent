"""
Ragas evaluation dataset loaded from rag_dataset.json.

This module provides the rag_dataset fixture for tests,
loading the JSON dataset with proper type handling.
"""

import json
from pathlib import Path

DATASET_PATH = Path(__file__).resolve().parent / "rag_dataset.json"


def load_rag_dataset():
    """Load the rag dataset from JSON file."""
    with open(DATASET_PATH, encoding="utf-8") as f:
        return json.load(f)


rag_dataset = load_rag_dataset()
