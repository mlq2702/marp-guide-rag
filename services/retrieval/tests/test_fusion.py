from types import SimpleNamespace
import pytest
from fusion import normalise_scores, weighted_fusion


def test_normalise_scores():
    chunks = [
        SimpleNamespace(id=1),
        SimpleNamespace(id=2),
        SimpleNamespace(id=3)
    ]

    candidates = [
        (chunks[0], 24.0),
        (chunks[1], 12.0),
        (chunks[2], -2.0)
    ]

    assert normalise_scores(candidates) == {
        "1": 1.0,
        "2": 0.5,
        "3": 0.0
    }


def test_weighted_fusion_combines_rankings():
    first = SimpleNamespace(id=1)
    second = SimpleNamespace(id=2)
    third = SimpleNamespace(id=3)

    dense = [
        (first, 0.8),
        (second, 0.4)
    ]

    bm25 = [
        (second, 12.0),
        (third, 6.0)
    ]

    results = weighted_fusion(dense, bm25, top_k=2)

    assert [chunk.id for chunk, _ in results] == [2, 1]

    assert [score for _, score in results] == pytest.approx([
        0.75, 0.5
    ])


def test_weighted_fusion_handles_missing_positive_scores():
    chunk = SimpleNamespace(id=1)

    assert normalise_scores([]) == {}
    assert normalise_scores([(chunk, 0.0)]) == {}

    assert weighted_fusion([], []) == []

    results = weighted_fusion(
        [(chunk, 0.8)], []
    )

    assert len(results) == 1
    assert results[0][0].id == 1
    assert results[0][1] == pytest.approx(0.5)
