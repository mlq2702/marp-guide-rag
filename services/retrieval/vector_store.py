import os
from qdrant_client import QdrantClient

def connect_qdrant():
    #localhost added for local testing
    url=os.getenv("QDRANT_URL", "http://localhost:6333")

    return QdrantClient(url=url)

def fetch_indexed_chunks(client, collection_name, page_size=100):
    chunks = []
    offset = None

    #retrieve all indexed chunks using pagination
    while True:
        points, next_offset = client.scroll(
            collection_name=collection_name,
            limit=page_size,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        chunks.extend(points)

        if next_offset is None:
            break

        offset = next_offset

    return chunks
