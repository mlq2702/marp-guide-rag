import uuid
from qdrant_client import QdrantClient, models

COLLECTION_NAME = "marp_chunks_v2"

def connect_qdrant(url="http://localhost:6333"):
    #connect to vector database
    return QdrantClient(url=url)

def ensure_collection(client):
    #Creating the collection only if it doesn't alreadyt exist
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE)
        )

def store_chunks(client, chunks, embeddings):
    #each chunk should have only ONE embedding
    if len(chunks) != len(embeddings):
        raise ValueError("mismatch in chunks and embeddings count")
    
    if not chunks:
        return 0

    points = []

    for index, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        #generating an id for this chunk and document version 
        point_id = str(uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"{chunk['document_id']}:{chunk['content_hash']}:{index}"
        ))

        #generating a list of the points to be stored in qdrant
        points.append(models.PointStruct(
            id=point_id,
            vector=embedding,
            payload=chunk
        ))

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
        wait=True
    )

    return len(points)
