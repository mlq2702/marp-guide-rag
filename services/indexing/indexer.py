from sentence_transformers import SentenceTransformer

def chunk_document(document, chunk_size=200, overlap=30):

    #chunk size is provisional until we test it with our embedding model and see the actual token value

    #Making sure the values are valid so we don't get stuck in the loop
    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk size or overlap")

    chunks = []

    #processing each page separately so we keep the correct page references
    for page in document["pages"]:

        #all words from the current page only
        words = page["text"].split()
        start = 0

        while start < len(words):

            #end is the limit so we don't go past the page actual word count
            end = min(start + chunk_size, len(words))

            #the selected words are joined back into a string of the chunk size or less
            chunk_text = " ".join(words[start:end])

            chunks.append({
                "text": chunk_text,
                "document_id": document["document_id"],
                "content_hash": document["content_hash"],
                "title": document["title"],
                "url": document["url"],
                "page_number": page["page_number"]
            })

            #break the loop if no more words left in the page
            if end == len(words):
                break

            #Here we are repeating some words (from a previous chunk) in the next chunk to preserve context (hopefully)
            start = end - overlap

    return chunks

def generate_embeddings(chunks, model):
    #get text from each chunk
    texts = [chunk["text"] for chunk in chunks]

    if not texts:
        return []

    #generate the embeddings
    embeddings = model.encode(texts, batch_size=32)

    #Converting NumPy arrays into regular Python lists so Qdrant can handle them
    return embeddings.tolist()