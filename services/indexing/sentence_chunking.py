
import re

from token_chunking import chunk_document_token_aware


def count_tokens(text, tokenizer):
    return len(tokenizer.encode(
        text,
        add_special_tokens=True,
        truncation=False,
        verbose=False
    ))


def split_sentences(text):
    # Split at likely sentence boundaries, not decimal numbers
    return re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text.strip())


def chunk_document_sentence_aware(
    document, tokenizer, max_tokens=256, overlap=32
):
    budget = max_tokens - tokenizer.num_special_tokens_to_add(pair=False)

    if budget <= 0 or not 0 <= overlap < budget:
        raise ValueError("Invalid token limit or overlap")
                         
    chunks = []

    for page in document["pages"]:
        if not page["text"].strip():
            continue

        sentences = split_sentences(page["text"])
        start = 0

        while start < len(sentences):

            # Use sliding windows when a single sentence is too long
            if count_tokens(sentences[start], tokenizer) > max_tokens:
                temporary_document = {
                    **document,
                    "pages": [{
                        **page,
                        "text": sentences[start]
                    }]
                }

                chunks.extend(chunk_document_token_aware(
                    temporary_document,
                    tokenizer,
                    max_tokens=max_tokens,
                    overlap=overlap
                ))

                start += 1
                continue

            end = start + 1

            # Group complete sentences within the token limit
            while end < len(sentences):
                candidate = " ".join(sentences[start:end + 1])

                if count_tokens(candidate, tokenizer) > max_tokens:
                    break

                end += 1

            text = " ".join(sentences[start:end])

            chunks.append({
                "text": text,
                "document_id": document["document_id"],
                "content_hash": document["content_hash"],
                "title": document["title"],
                "url": document["url"],
                "page_number": page["page_number"]
            })

            if end == len(sentences):
                break

            # Reuse complete sentences as overlap when possible
            next_start = end

            while next_start > start + 1:
                candidate = " ".join(
                    sentences[next_start - 1:end]
                )

                overlap_tokens = len(tokenizer.encode(
                    candidate,
                    add_special_tokens=False,
                    truncation=False,
                    verbose=False
                ))

                if overlap_tokens > overlap:
                    break

                # Leave enough space for the next new sentence
                next_chunk = " ".join(
                    sentences[next_start - 1:end + 1]
                )

                if count_tokens(next_chunk, tokenizer) > max_tokens:
                    break

                next_start -= 1

            start = next_start

    return chunks
