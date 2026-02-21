import pytest

from idea_board.providers import ProviderError, _parse_openrouter_response


def test_parse_openrouter_response_with_string_content() -> None:
    payload = {
        "choices": [
            {
                "message": {
                    "content": "hello world",
                }
            }
        ]
    }

    assert _parse_openrouter_response(payload) == "hello world"


def test_parse_openrouter_response_raises_without_text() -> None:
    payload = {"choices": [{"message": {"content": []}}]}

    with pytest.raises(ProviderError, match="did not contain text output"):
        _parse_openrouter_response(payload)
