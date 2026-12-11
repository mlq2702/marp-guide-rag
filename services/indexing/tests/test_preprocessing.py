from copy import deepcopy

import pytest

from preprocessing import clean_document, remove_cover_page


@pytest.fixture
def document():
    return {
        "document_id": "doc-001",
        "content_hash": "hash-001",
        "title": "Research Regulations",
        "url": "https://example.com/regulations.pdf",
        "pages": [
            {
                "page_number": 1,
                "text": "Research Regulations\nMARP 2026-27"
            },
            *[
                {
                    "page_number": number,
                    "text": (
                        "MARP 2026-27\n"
                        "Research Regulations\n"
                        "PR 2.4 Progression requirements\n"
                        "See Research Regulations for details.\n"
                        f"Version 1.0 {number - 1}"
                    )
                }
                for number in range(2, 6)
            ]
        ]
    }


def test_removes_recurring_headers_and_footers(document):
    result = clean_document(document)

    for page in result["pages"][1:]:
        assert page["text"] == (
            "PR 2.4 Progression requirements\n"
            "See Research Regulations for details."
        )


def test_preserves_cover_page(document):
    result = clean_document(document)

    assert result["pages"][0] == document["pages"][0]


def test_preserves_metadata(document):
    result = clean_document(document)

    for field in ("document_id", "content_hash", "title", "url"):
        assert result[field] == document[field]

    assert [
        page["page_number"] for page in result["pages"]
    ] == [
        page["page_number"] for page in document["pages"]
    ]


def test_does_not_modify_original_document(document):
    original = deepcopy(document)

    clean_document(document)

    assert document == original


def test_does_not_remove_nonrecurring_headers(document):
    document["pages"] = document["pages"][:2]

    result = clean_document(document)

    assert result == document


@pytest.fixture
def cover_text():
    return (
        "MANUAL OF ACADEMIC REGULATIONS\n"
        "AND PROCEDURES 2026-27\n"
        "RESEARCH REGULATIONS\n"
        "(APPLICABLE FROM OCTOBER 2026)\n"
        "Academic Quality, Standards and Conduct\n"
        "Student and Education Services\n"
        "MARP 2026-27"
    )


def test_excludes_conventional_cover(document, cover_text):
    document["pages"][0]["text"] = cover_text

    result = remove_cover_page(document)

    assert result["pages"] == document["pages"][1:]
    assert result["pages"][0]["page_number"] == 2

    # The original document must remain unchanged
    assert document["pages"][0]["text"] == cover_text


@pytest.mark.parametrize("position", ["before", "after"])
def test_preserves_cover_with_additional_content(
    document, cover_text, position
):
    notice = "NOTICE: These regulations are undergoing review."

    if position == "before":
        text = notice + "\n" + cover_text
    else:
        text = cover_text + "\n" + notice

    document["pages"][0]["text"] = text

    assert remove_cover_page(document) == document


def test_preserves_non_cover_first_page(document):
    document["pages"][0]["text"] = (
        "PR 2.4 Progression requirements"
    )

    assert remove_cover_page(document) == document
