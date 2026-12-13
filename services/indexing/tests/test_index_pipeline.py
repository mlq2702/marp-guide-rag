from unittest.mock import Mock

import index_pipeline


def test_index_document_uses_sentence_aware_pipeline(monkeypatch):
    document = {"pages": [{"text": "Header\nAcademic regulations"}]}
    cleaned_document = {"pages": [{"text": "Academic regulations"}]}
    chunks = [{"text": "Academic regulations"}]
    embeddings = [[0.1, 0.2, 0.3]]

    model = Mock()
    model.max_seq_length = 256

    client = Mock()

    fetch = Mock(return_value=document)
    clean = Mock(return_value=cleaned_document)
    chunk = Mock(return_value=chunks)
    embed = Mock(return_value=embeddings)
    store = Mock(return_value=1)

    monkeypatch.setattr(
        index_pipeline, "fetch_document_pages", fetch
    )
    monkeypatch.setattr(
        index_pipeline, "clean_document", clean
    )
    monkeypatch.setattr(
        index_pipeline, "chunk_document_sentence_aware", chunk
    )
    monkeypatch.setattr(
        index_pipeline, "generate_embeddings", embed
    )
    monkeypatch.setattr(
        index_pipeline, "store_chunks", store
    )

    result = index_pipeline.index_document(
        "document-1",
        "hash-1",
        model,
        client,
        "http://extraction:8003"
    )

    fetch.assert_called_once_with(
        "document-1", "hash-1", "http://extraction:8003"
    )

    clean.assert_called_once_with(document)

    chunk.assert_called_once_with(
        cleaned_document,
        model.tokenizer,
        max_tokens=256,
        overlap=32
    )

    embed.assert_called_once_with(chunks, model)

    store.assert_called_once_with(
        client, chunks, embeddings
    )

    assert result == 1
