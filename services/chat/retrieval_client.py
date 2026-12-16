import os
import requests


def retrieve_chunks(query, top_k=5):
    #retrieval service address
    base_url = os.getenv(
        "RETRIEVAL_BASE_URL", "http://localhost:8001"
    )

    #sending question back to retrieval
    response = requests.post(
        f"{base_url.rstrip('/')}/search",
        json={"query": query, "top_k": top_k},
        timeout=30
    )

    #exception raise in case http fails
    response.raise_for_status()

    return response.json()["results"]

#health check
def check_retrieval_health():
    base_url = os.getenv(
        "RETRIEVAL_BASE_URL", "http://localhost:8001"
    )

    response = requests.get(
        f"{base_url.rstrip('/')}/health",
        timeout=2
    )

    return response.status_code == 200