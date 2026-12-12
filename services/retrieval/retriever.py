from bm25 import rank_bm25_chunks
from fusion import weighted_fusion
from vector_store import fetch_indexed_chunks

COLLECTION_NAME = "marp_chunks_v2"
CANDIDATE_LIMIT = 20
DENSE_WEIGHT = 0.5

def search_dense_candidates(query, model, client, top_k=20):
    #converts user's question into an embedding
    query_vector = model.encode(query).tolist()

     #searches in Qdrant for the most similar chunks
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
        with_payload=True
    ).points

    return [(point, point.score) for point in results]

def search_chunks (query, model, client, top_k=5):
    dense_candidates = search_dense_candidates(
        query, model, client, CANDIDATE_LIMIT
    )

    #retrieves the indexed corpus for lexical search
    chunks = fetch_indexed_chunks(client, COLLECTION_NAME)

    bm25_candidates = rank_bm25_chunks(
        query, chunks, CANDIDATE_LIMIT
    )

    #combine dense and lexical search results
    results = weighted_fusion(
        dense_candidates,
        bm25_candidates,
        top_k=top_k,
        dense_weight=DENSE_WEIGHT
    )

    #returns the retrieved chunks in the API contract format we stablished
    return [
        {
            "text": point.payload["text"],
            "chunk_id": str(point.id),
            "score": score,
            "metadata": {
                "document_id": point.payload["document_id"],
                "content_hash": point.payload["content_hash"],
                "title": point.payload["title"],
                "page_number": point.payload["page_number"],
                "url": point.payload["url"]
            }
        }
        for point, score in results
    ]