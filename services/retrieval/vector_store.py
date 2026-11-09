import os
from qdrant_client import QdrantClient

def connect_qdrant():
    #localhost added for local testing
    url=os.getenv("QDRANT_URL", "http://localhost:6333")

    return QdrantClient(url=url)