from unittest.mock import Mock

import llm_client


def test_generate_answer_includes_source_metadata(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "test-model")

    chunks = [
        {
            "text": "Students may submit an academic appeal.",
            "metadata": {
                "title": "Academic Regulations 2026-27",
                "page_number": 12
            }
        },
        {
            "text": "Appeals must follow the specified procedures.",
            "metadata": {
                "title": "Appeal Procedures 2025-26",
                "page_number": 4
            }
        }
    ]

    expected_answer = (
        "Students may submit an academic appeal [1]."
    )

    response = Mock()
    response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": expected_answer
                }
            }
        ]
    }

    post = Mock(return_value=response)

    monkeypatch.setattr(
        llm_client.requests, "post", post
    )

    answer = llm_client.generate_answer(
        "Can students submit an appeal?", chunks
    )

    assert answer == expected_answer

    post.assert_called_once()
    response.raise_for_status.assert_called_once()

    payload = post.call_args.kwargs["json"]

    assert payload["model"] == "test-model"

    context = payload["messages"][1]["content"]

    assert (
        "[1]\n"
        "Document: Academic Regulations 2026-27\n"
        "Page: 12\n"
        "Text: Students may submit an academic appeal."
    ) in context

    assert (
        "[2]\n"
        "Document: Appeal Procedures 2025-26\n"
        "Page: 4\n"
        "Text: Appeals must follow the specified procedures."
    ) in context

    assert "Can students submit an appeal?" in context
