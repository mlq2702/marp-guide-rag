import uuid
from unittest.mock import Mock

import pytest
from qdrant_client import QdrantClient, models

from services.retrieval import retriever


@pytest.fixture
def qdrant(monkeypatch):
    client = QdrantClient(
        url="http://localhost:16333",
        timeout=5
    )

    collection = f"test_retrieval_{uuid.uuid4().hex}"

    try:
        #Setup: create an isolated collection
        client.create_collection(
            collection_name=collection,
            vectors_config=models.VectorParams(
                size=3,
                distance=models.Distance.COSINE
            )
        )

        try:
            monkeypatch.setattr(
                retriever, "COLLECTION_NAME", collection
            )

            yield client, collection

        finally:
            #Remove only the test collection
            client.delete_collection(
                collection_name=collection
            )

    finally:
        client.close()


def test_retrieval_with_real_qdrant(qdrant):
    client, collection = qdrant

    metadata = {
        "document_id": "test-document",
        "content_hash": "test-hash",
        "title": "Academic Regulations",
        "page_number": 3,
        "url": "https://example.com/regulations.pdf"
    }

    #Arrange: store chunks with known similarity scores
    client.upsert(
        collection_name=collection,
        points=[
            models.PointStruct(
                id=1,
                vector=[1.0, 0.0, 0.0],
                payload={
                    **metadata,
                    "text": "Academic appeal regulations"
                }
            ),
            models.PointStruct(
                id=2,
                vector=[0.8, 0.6, 0.0],
                payload={
                    **metadata,
                    "text": "Assessment regulations"
                }
            ),
            models.PointStruct(
                id=3,
                vector=[0.0, 1.0, 0.0],
                payload={
                    **metadata,
                    "text": "Library opening hours"
                }
            )
        ],
        wait=True
    )

    model = Mock()
    model.encode.return_value.tolist.return_value = [
        1.0, 0.0, 0.0
    ]

    #Execute the actual retrieval implementation
    results = retriever.search_chunks(
        "Academic appeals", model, client, top_k=2
    )

    #Assert: verify ranking, result limit and metadata
    assert len(results) == 2

    assert [result["chunk_id"] for result in results] == [
        "1", "2"
    ]

    assert results[0]["score"] > results[1]["score"]

    assert results[0]["text"] == "Academic appeal regulations"
    assert results[0]["metadata"] == metadata
