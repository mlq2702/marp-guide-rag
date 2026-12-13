import math
import re
from collections import Counter


def tokenize(text):
    return re.findall(r"[^\W_]+", text.casefold())


def calculate_bm25_scores(query, texts, k1=1.5, b=0.75):
    query_terms = set(tokenize(query))

    tokenized_texts = [tokenize(text) for text in texts]

    document_count = len(tokenized_texts)

    if document_count == 0:
        return []

    average_length = (
        sum(len(tokens) for tokens in tokenized_texts)
        / document_count
    )

    if average_length == 0:
        return [0.0] * document_count

    term_frequencies = [
        Counter(tokens) for tokens in tokenized_texts
    ]

    #calculates how many chuks contain each query term
    document_frequencies = {
        term: sum(
            term in frequencies
            for frequencies in term_frequencies
        )
        for term in query_terms
    }

    #calculates inverse document frequency
    idf = {
        term: math.log(
            1 + (
                document_count - frequency + 0.5
            ) / (frequency + 0.5)
        )
        for term, frequency in document_frequencies.items()
    }

    scores = []

    for tokens, frequencies in zip(
        tokenized_texts, term_frequencies
    ):
        score = 0.0

        for term in sorted(query_terms):
            frequency = frequencies[term]

            if frequency == 0:
                continue

            #accounts for term frequency and chunk length
            denominator = frequency + k1 * (
                1 - b + b * len(tokens) / average_length
            )

            score += idf[term] * (
                frequency * (k1 + 1)
            ) / denominator

        scores.append(score)

    return scores

def rank_bm25_chunks(query, chunks, top_k=20):
    texts = [
        chunk.payload["text"]
        for chunk in chunks
    ]

    scores = calculate_bm25_scores(query, texts)

    # Keep only chunks with matching query terms
    ranked = [
        (chunk, score)
        for chunk, score in zip(chunks, scores)
        if score > 0
    ]

    # Sort by score and use the chunk ID to break ties
    ranked.sort(
        key=lambda item: (-item[1], str(item[0].id))
    )

    return ranked[:top_k]

