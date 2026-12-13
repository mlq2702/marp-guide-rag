from types import SimpleNamespace
from bm25 import calculate_bm25_scores, rank_bm25_chunks


def test_bm25_prioritises_rare_terms():
    texts = [
        "appeal procedure",
        "regulation procedure",
        "regulation policy"
    ]

    scores = calculate_bm25_scores(
        "appeal regulation", texts
    )

    assert scores[0] > scores[1]
    assert scores[1] == scores[2]


def test_bm25_term_frequency_and_length():
    texts = [
        "appeal appeal rule",
        "appeal policy rule",
        "appeal policy rule extra information"
    ]

    scores = calculate_bm25_scores("appeal", texts)

    assert scores[0] > scores[1] > scores[2]


def test_bm25_handles_missing_terms_and_empty_input():
    texts = [
        "Academic appeal regulations",
        "Library opening hours"
    ]

    scores = calculate_bm25_scores("APPEAL?", texts)

    assert scores[0] > 0
    assert scores[1] == 0

    assert calculate_bm25_scores("", texts) == [0.0, 0.0]
    assert calculate_bm25_scores("appeal", []) == []
    assert calculate_bm25_scores("appeal", [""]) == [0.0]

def test_bm25_ranking_and_result_limit():
    chunks = [
        SimpleNamespace(
            id=1, payload={"text": "appeal procedure"}
        ),
        SimpleNamespace(
            id=2, payload={"text": "appeal appeal procedure"}
        ),
        SimpleNamespace(
            id=3, payload={"text": "library opening hours"}
        )
    ]

    results = rank_bm25_chunks("appeal", chunks, top_k=20)

    assert [chunk.id for chunk, score in results] == [2, 1]

    limited = rank_bm25_chunks("appeal", chunks, top_k=1)

    assert len(limited) == 1
    assert limited[0][0].id == 2
