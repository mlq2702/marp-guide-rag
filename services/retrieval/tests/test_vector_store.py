from unittest.mock import Mock
from vector_store import fetch_indexed_chunks


def test_fetch_indexed_chunks_with_pagination():
    client = Mock()

    client.scroll.side_effect = [
        (["chunk1", "chunk2"], "next-page"),
        (["chunk3"], None)
    ]

    chunks = fetch_indexed_chunks(
        client, "test_collection", page_size=2
    )

    assert chunks == ["chunk1", "chunk2", "chunk3"]
    assert client.scroll.call_count == 2

    first_call, second_call = client.scroll.call_args_list

    assert first_call.kwargs["offset"] is None
    assert second_call.kwargs["offset"] == "next-page"
    assert first_call.kwargs["with_vectors"] is False
