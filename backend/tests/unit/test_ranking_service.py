from types import SimpleNamespace

from app.services.ranking_service import (
    reciprocal_rank_fusion,
)


def test_rrf_combines_rankings():

    chunk_a = SimpleNamespace(id=1)
    chunk_b = SimpleNamespace(id=2)
    chunk_c = SimpleNamespace(id=3)

    vector_results = [
        {"chunk": chunk_a},
        {"chunk": chunk_b},
    ]

    keyword_results = [
        {"chunk": chunk_b},
        {"chunk": chunk_c},
    ]

    results = reciprocal_rank_fusion([vector_results, keyword_results])

    assert results[0]["chunk"].id == 2
    assert results[1]["chunk"].id == 1
    assert results[2]["chunk"].id == 3
