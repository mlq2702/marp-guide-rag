import re
import pytest

from token_chunking import chunk_document_token_aware
from sentence_chunking import chunk_document_sentence_aware


class FixtureTokenizer:
    def num_special_tokens_to_add(self, pair=False):
        return 2

    def __call__(self, text, **kwargs):
        return {
            "offset_mapping": [
                match.span()
                for match in re.finditer(r"\w+|[^\w\s]", text)
            ]
        }

    def encode(self, text, add_special_tokens=True, **kwargs):
        count = len(self(text)["offset_mapping"])

        if add_special_tokens:
            count += 2

        return [0] * count


@pytest.fixture
def tokenizer():
    return FixtureTokenizer()


@pytest.fixture
def document():
    return {
        "document_id": "doc-001",
        "content_hash": "hash-001",
        "title": "Academic Regulations",
        "url": "https://example.com/regulations.pdf",
        "pages": [
            {
                "page_number": 1,
                "text": "one two three four five six seven eight nine"
            }
        ]
    }


def test_token_limit_and_overlap(document, tokenizer):
    chunks = chunk_document_token_aware(
        document, tokenizer, max_tokens=8, overlap=2
    )

    assert [chunk["text"] for chunk in chunks] == [
        "one two three four five six",
        "five six seven eight nine"
    ]

    assert all(
        len(tokenizer.encode(chunk["text"])) <= 8
        for chunk in chunks
    )


def test_handles_long_punctuation_sequences(document, tokenizer):
    document["pages"][0]["text"] = "." * 40

    chunks = chunk_document_token_aware(
        document, tokenizer, max_tokens=8, overlap=2
    )

    assert len(chunks) > 1

    assert all(
        len(tokenizer.encode(chunk["text"])) <= 8
        for chunk in chunks
    )


def test_preserves_metadata(document, tokenizer):
    chunks = chunk_document_token_aware(
        document, tokenizer, max_tokens=8, overlap=2
    )

    for chunk in chunks:
        for field in ("document_id", "content_hash", "title", "url"):
            assert chunk[field] == document[field]

        assert chunk["page_number"] == 1


def test_does_not_merge_pages(document, tokenizer):
    document["pages"].append({
        "page_number": 2,
        "text": "academic appeals"
    })

    chunks = chunk_document_token_aware(
        document, tokenizer, max_tokens=8, overlap=2
    )

    assert chunks[-1]["text"] == "academic appeals"
    assert chunks[-1]["page_number"] == 2


def test_ignores_empty_pages(document, tokenizer):
    document["pages"] = [
        {"page_number": 1, "text": "   "}
    ]

    assert chunk_document_token_aware(
        document, tokenizer
    ) == []


def test_rejects_invalid_overlap(document, tokenizer):
    with pytest.raises(ValueError):
        chunk_document_token_aware(
            document, tokenizer, max_tokens=8, overlap=6
        )


def test_sentence_grouping_and_overlap(document, tokenizer):
    document["pages"][0]["text"] = (
        "One two. Three four. Five six."
    )

    chunks = chunk_document_sentence_aware(
        document, tokenizer, max_tokens=8, overlap=3
    )

    assert [chunk["text"] for chunk in chunks] == [
        "One two. Three four.",
        "Three four. Five six."
    ]

    assert all(
        len(tokenizer.encode(chunk["text"])) <= 8
        for chunk in chunks
    )


def test_long_sentence_uses_sliding_window(document, tokenizer):
    document["pages"][0]["text"] = (
        "One two three four five six seven eight nine."
    )

    chunks = chunk_document_sentence_aware(
        document, tokenizer, max_tokens=8, overlap=2
    )

    expected = chunk_document_token_aware(
        document, tokenizer, max_tokens=8, overlap=2
    )

    assert len(chunks) > 1
    assert chunks == expected


def test_sentence_chunking_preserves_metadata(document, tokenizer):
    document["pages"].append({
        "page_number": 2,
        "text": "Academic appeals."
    })

    chunks = chunk_document_sentence_aware(
        document, tokenizer
    )

    assert len(chunks) == 2

    for chunk, page in zip(chunks, document["pages"]):
        assert chunk["page_number"] == page["page_number"]
        assert chunk["text"] == page["text"]

        for field in ("document_id", "content_hash", "title", "url"):
            assert chunk[field] == document[field]
