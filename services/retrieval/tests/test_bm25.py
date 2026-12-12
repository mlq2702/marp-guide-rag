from bm25 import calculate_bm25_scores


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
