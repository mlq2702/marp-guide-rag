import sys
from collections import Counter
from pathlib import Path

from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "indexing"))

from index_pipeline import index_document
from vector_store import (
    COLLECTION_NAME,
    connect_qdrant,
    ensure_collection
)


SOURCE_COLLECTION = "marp_chunks"
QDRANT_URL = "http://127.0.0.1:6333"
EXTRACTION_URL = "http://127.0.0.1:8003"


def get_document_inventory(client, collection):
    inventory = Counter()
    offset = None

    while True:
        points, next_offset = client.scroll(
            collection_name=collection,
            limit=100,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        for point in points:
            key = (
                point.payload["document_id"],
                point.payload["content_hash"]
            )

            inventory[key] += 1

        if next_offset is None:
            break

        offset = next_offset

    return inventory


def main():
    client = connect_qdrant(QDRANT_URL)

    try:
        #protect the original collection
        if SOURCE_COLLECTION == COLLECTION_NAME:
            raise ValueError("Source and target must differ")

        if not client.collection_exists(SOURCE_COLLECTION):
            raise RuntimeError("Source collection not found")

        if client.collection_exists(COLLECTION_NAME):
            raise RuntimeError("Target collection already exists")

        original = get_document_inventory(
            client, SOURCE_COLLECTION
        )

        if not original:
            raise RuntimeError("Source collection is empty")

        print("Source collection:", SOURCE_COLLECTION)
        print("Original chunks:", sum(original.values()))
        print("Document versions:", len(original))

        #prevent unexpected migration of multiple document versions
        document_ids = {
            document_id
            for document_id, _ in original
        }

        if len(document_ids) != len(original):
            raise RuntimeError(
                "Multiple versions of a document found"
            )

        model = SentenceTransformer(
            "all-MiniLM-L6-v2", device="cpu"
        )

        ensure_collection(client)

        expected = Counter()

        #reuse the production indexing pipeline
        for number, (document_id, content_hash) in enumerate(
            sorted(original), start=1
        ):
            chunk_count = index_document(
                document_id,
                content_hash,
                model,
                client,
                EXTRACTION_URL
            )

            if chunk_count == 0:
                raise RuntimeError(
                    f"No chunks generated for {document_id}"
                )

            expected[(document_id, content_hash)] = chunk_count

            print(
                f"[{number}/{len(original)}] "
                f"{document_id}: "
                f"{original[(document_id, content_hash)]} "
                f"-> {chunk_count} chunks"
            )

        #verify the migrated collection
        migrated = get_document_inventory(
            client, COLLECTION_NAME
        )

        if migrated != expected:
            raise RuntimeError("Migrated inventory mismatch")

        #verify that the source inventory remains unchanged
        if get_document_inventory(
            client, SOURCE_COLLECTION
        ) != original:
            raise RuntimeError("Source inventory changed")

        print("\n--- MIGRATION COMPLETE ---")
        print("Source collection:", SOURCE_COLLECTION)
        print("Original chunks:", sum(original.values()))
        print("Target collection:", COLLECTION_NAME)
        print("Migrated chunks:", sum(migrated.values()))
        print("Migrated documents:", len(migrated))
        print("Source inventory preserved")

    finally:
        client.close()


if __name__ == "__main__":
    main()
