def normalise_scores(candidates):
    maximum = max(
        (score for _, score in candidates),
        default=0.0
    )

    if maximum <= 0:
        return {}

    return {
        str(chunk.id): max(0.0, score) / maximum
        for chunk, score in candidates
    }


def weighted_fusion(
    dense_candidates,
    bm25_candidates,
    top_k=5,
    dense_weight=0.5
):
    if not 0 <= dense_weight <= 1:
        raise ValueError("Invalid fusion weight")

    bm25_weight = 1 - dense_weight

    dense_scores = normalise_scores(dense_candidates)
    bm25_scores = normalise_scores(bm25_candidates)

    #combine candidates using their IDs to avoid duplicates
    chunks = {
        str(chunk.id): chunk
        for chunk, _ in dense_candidates + bm25_candidates
    }

    results = []

    for chunk_id, chunk in chunks.items():
        score = (
            dense_weight * dense_scores.get(chunk_id, 0.0)
            + bm25_weight * bm25_scores.get(chunk_id, 0.0)
        )

        if score > 0:
            results.append((chunk, score))

    #rank by combined score and break ties using chunk IDs
    results.sort(
        key=lambda item: (-item[1], str(item[0].id))
    )

    return results[:top_k]
