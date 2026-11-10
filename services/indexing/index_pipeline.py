from extraction_client import fetch_document_pages
from indexer import chunk_document, generate_embeddings
from vector_store import store_chunks

def index_document(document_id, content_hash, model, client, base_url):
    #get pages from Extraction
    document= fetch_document_pages(document_id, content_hash, base_url)

    #Split document into chunks and then generate the embeddings of each chunk
    chunks=chunk_document(document)
    embeddings = generate_embeddings(chunks, model)

    #store intro Qdrant
    return store_chunks(client, chunks, embeddings)