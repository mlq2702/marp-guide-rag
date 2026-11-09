COLLECTION_NAME = "marp_chunks"

def search_chunks (query, model, client, top_k=5):
    #converts user's questino into an embedding
    query_vector=model.encode(query).tolist()

    #Searches in Qdrant for the most similar chunks
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
        with_payload=True
    ).points

    #returns the retrieved chunks in the API contract format we stablished
    return [
        {
            "text": point.payload["text"],
            "chunk_id": str(point.id),
            "score": point.score,
            "metadata": {
                "document_id": point.payload["document_id"],
                "content_hash": point.payload["content_hash"],
                "title": point.payload["title"],
                "page_number": point.payload["page_number"],
                "url": point.payload["url"]
            }
        }
        for point in results
    ]