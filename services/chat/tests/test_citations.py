import pytest

from citations import validate_citations


@pytest.fixture
def chunks():
    return [
        {
            "metadata": {
                "title": "Academic Regulations",
                "page_number": 12,
                "url": "https://example.com/academic.pdf"
            }
        },
        {
            "metadata": {
                "title": "Academic Regulations",
                "page_number": 12,
                "url": "https://example.com/academic.pdf"
            }
        },
        {
            "metadata": {
                "title": "General Regulations",
                "page_number": 8,
                "url": "https://example.com/general.pdf"
            }
        }
    ]


def test_citations_preserve_original_metadata(chunks):
    answer, citations = validate_citations(
        "Students must follow these procedures [1] and [3].",
        chunks
    )

    assert answer == (
        "Students must follow these procedures [1] and [2]."
    )

    assert citations == [
        chunks[0]["metadata"],
        chunks[2]["metadata"]
    ]


def test_citations_are_deduplicated_and_renumbered(chunks):
    answer, citations = validate_citations(
        "First requirement [3]. Second requirement [1][2].",
        chunks
    )

    assert answer == (
        "First requirement [1]. Second requirement [2][2]."
    )

    assert citations == [
        chunks[2]["metadata"],
        chunks[0]["metadata"]
    ]


@pytest.mark.parametrize("answer", [
    "An unsupported answer.",
    "An answer with fabricated references [1][99].",
    "An answer with an invalid reference [0].",
    "NO_SOURCE_FOUND"
])
def test_rejects_unsupported_answers(answer, chunks):
    assert validate_citations(answer, chunks) is None
