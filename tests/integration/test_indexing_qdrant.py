import uuid

import pytest

from services.indexing import vector_store as indexing_store


def test_indexing_stores_chunks_without_duplicates(monkeypatch):
    client = indexing_store.connect_qdrant(
        url="http://127.0.0.1:16333"
    )

    collection = f"test_indexing_{uuid.uuid4().hex}"

    monkeypatch.setattr(
        indexing_store, "COLLECTION_NAME", collection
    )

    try:
        #Isolated collection
        indexing_store.ensure_collection(client)

        metadata = {
            "document_id": "test-document",
            "content_hash": "test-hash",
            "title": "Academic Regulations",
            "url": "https://example.com/regulations.pdf"
        }

        chunks = [
            {
                **metadata,
                "page_number": 1,
                "text": "Academic appeal regulations"
            },
            {
                **metadata,
                "page_number": 2,
                "text": "Assessment regulations"
            }
        ]

        embeddings = [
            [1.0] + [0.0] * 383,
            [0.0, 1.0] + [0.0] * 382
        ]

        #store chunks using the actual indexing code
        stored = indexing_store.store_chunks(
            client, chunks, embeddings
        )

        assert stored == 2

        points, _ = client.scroll(
            collection_name=collection,
            limit=10,
            with_payload=True,
            with_vectors=True
        )

        assert len(points) == 2

        points.sort(key=lambda point: point.payload["page_number"])

        for point, chunk, embedding in zip(
            points, chunks, embeddings
        ):
            assert point.payload == chunk
            assert len(point.vector) == 384
            assert point.vector == pytest.approx(embedding)

        original_ids = {point.id for point in points}

        #Index the same document version again
        indexing_store.ensure_collection(client)

        indexing_store.store_chunks(
            client, chunks, embeddings
        )

        #Assert: repeated indexing does not create duplicates
        repeated_points, _ = client.scroll(
            collection_name=collection,
            limit=10
        )

        assert len(repeated_points) == 2
        assert {point.id for point in repeated_points} == original_ids

    finally:
        try:
            client.delete_collection(
                collection_name=collection
            )
        finally:
            client.close()