import requests

def fetch_document_pages(document_id, content_hash, base_url):
    #based on API contracts
    url=f"{base_url.rstrip('/')}/documents/{document_id}/contents/{content_hash}/pages"

    response = requests.get(url, timeout=10)

    #raise and error if the servers returns an HTTP error
    response.raise_for_status()

    return response.json()
