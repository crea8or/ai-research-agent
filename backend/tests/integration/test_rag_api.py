import pytest


@pytest.mark.integration
def test_rag_requires_authentication(client):

    response = client.post(
        "/ai/rag",
        json={
            "question": "What is RAG?",
        },
    )

    assert response.status_code == 401


@pytest.mark.integration
def test_rag_rejects_empty_question(
    client,
    authenticated_headers,
):

    response = client.post(
        "/ai/rag",
        headers=authenticated_headers,
        json={
            "question": "",
        },
    )

    assert response.status_code == 422
