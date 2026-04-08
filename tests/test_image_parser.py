import base64
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from src.image_parser import parse_contract_image


def test_raises_file_not_found():
    with pytest.raises(FileNotFoundError):
        parse_contract_image("/nonexistent/path/file.jpg")


def test_raises_value_error_on_unsupported_format(tmp_path):
    fake_pdf = tmp_path / "contract.pdf"
    fake_pdf.write_bytes(b"fake content")
    with pytest.raises(ValueError, match="Unsupported file format"):
        parse_contract_image(str(fake_pdf))


def test_returns_extracted_text(tmp_path):
    fake_image = tmp_path / "contract.jpg"
    fake_image.write_bytes(b"fake image bytes")

    mock_response = MagicMock()
    mock_response.choices[0].message.content = "EXTRACTED CONTRACT TEXT"
    mock_response.usage.prompt_tokens = 100
    mock_response.usage.completion_tokens = 500
    mock_response.usage.total_tokens = 600

    with patch("src.image_parser.openai.OpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response

        result = parse_contract_image(str(fake_image))

    assert result.text == "EXTRACTED CONTRACT TEXT"


def test_sends_base64_image(tmp_path):
    fake_image = tmp_path / "contract.png"
    content = b"png image bytes"
    fake_image.write_bytes(content)

    mock_response = MagicMock()
    mock_response.choices[0].message.content = "TEXT"
    mock_response.usage.prompt_tokens = 100
    mock_response.usage.completion_tokens = 500
    mock_response.usage.total_tokens = 600

    with patch("src.image_parser.openai.OpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response

        parse_contract_image(str(fake_image))

    call_kwargs = mock_client.chat.completions.create.call_args
    messages = call_kwargs.kwargs["messages"]
    image_content = messages[0]["content"][0]
    expected_b64 = base64.b64encode(content).decode("utf-8")
    assert expected_b64 in image_content["image_url"]["url"]


def test_returns_token_counts(tmp_path):
    fake_image = tmp_path / "contract.jpg"
    fake_image.write_bytes(b"fake image bytes")

    mock_response = MagicMock()
    mock_response.choices[0].message.content = "TEXT"
    mock_response.usage.prompt_tokens = 100
    mock_response.usage.completion_tokens = 500
    mock_response.usage.total_tokens = 600

    with patch("src.image_parser.openai.OpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response

        result = parse_contract_image(str(fake_image))

    assert result.tokens["total_tokens"] == 600
    assert result.tokens["prompt_tokens"] == 100
    assert result.tokens["completion_tokens"] == 500
