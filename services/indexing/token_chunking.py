#checks whether the position between two tokens corresponds to a word boundary in the original text
def is_word_boundary(text, offsets, position):
    if position == 0 or position == len(offsets):
        return True

    previous_end = offsets[position - 1][1]
    next_start = offsets[position][0]

    return text[previous_end:next_start].isspace()


def chunk_document_token_aware(
    document, tokenizer, max_tokens=256, overlap=32
):
    #Reserve space for the model's special tokens
    budget = max_tokens - tokenizer.num_special_tokens_to_add(
        pair=False
    )

    if budget <= 0 or not 0 <= overlap < budget:
        raise ValueError("Invalid token limit or overlap")

    chunks = []

    for page in document["pages"]:
        text = page["text"].strip()

        if not text:
            continue

        #maps each token to its position in the original text
        offsets = tokenizer(
            text,
            add_special_tokens=False,
            truncation=False,
            return_offsets_mapping=True,
            verbose=False
        )["offset_mapping"]

        offsets = [
            (begin, end)
            for begin, end in offsets
            if end > begin
        ]

        start = 0

        while start < len(offsets):
            end = min(start + budget, len(offsets))

            #prefer ending at a word boundary when possible
            lower_bound = max(
                start + overlap + 1,
                end - 16
            )

            for position in range(end, lower_bound - 1, -1):
                if is_word_boundary(text, offsets, position):
                    end = position
                    break

            #tokenising a substring can produce a different number of tokens, so we check its actual length again
            # to make sure the embedding model won't truncate it
            while end > start:
                chunk_text = text[
                    offsets[start][0]:offsets[end - 1][1]
                ]

                token_count = len(tokenizer.encode(
                    chunk_text,
                    add_special_tokens=True,
                    truncation=False,
                    verbose=False
                ))

                if token_count <= max_tokens:
                    break

                end -= 1

            if end == start:
                raise ValueError("Unable to create a valid chunk")

            chunks.append({
                "text": chunk_text,
                "document_id": document["document_id"],
                "content_hash": document["content_hash"],
                "title": document["title"],
                "url": document["url"],
                "page_number": page["page_number"]
            })

            if end == len(offsets):
                break
            
            #Keep some content from the previous chunk to preserve context, while ensuring that we always move forward
            next_start = max(start + 1, end - overlap)

            #avoids starting inside a word when possible
            for position in range(next_start, end):
                if is_word_boundary(text, offsets, position):
                    next_start = position
                    break

            start = next_start

    return chunks