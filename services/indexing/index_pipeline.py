from extraction_client import fetch_document_pages
from indexer import generate_embeddings
from preprocessing import clean_document
from sentence_chunking import chunk_document_sentence_aware
from vector_store import store_chunks

def index_document(document_id, content_hash, model, client, base_url):
    #get pages from Extraction
    document= fetch_document_pages(document_id, content_hash, base_url)

    #removes recurring headers and footers
    cleaned_document = clean_document(document)

    #Split the document without exceeding the model's token limit
    chunks = chunk_document_sentence_aware(
        cleaned_document,
        model.tokenizer,
        max_tokens=model.max_seq_length,
        overlap=32
    )

    
    embeddings = generate_embeddings(chunks, model)

    #store intro Qdrant
    return store_chunks(client, chunks, embeddings)