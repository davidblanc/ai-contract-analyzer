import base64
import openai
from pathlib import Path
from typing import NamedTuple

VISION_PROMPT = """You are a precise legal document reader.
Extract ALL text from this contract image faithfully, preserving:
- Section numbers and headings (e.g. "CLAUSE 3.1 Payment Terms")
- Paragraph structure and numbering
- Tables, dates, names, and numeric values exactly as written
- Any handwritten annotations or stamps visible

Return ONLY the extracted text. Do not summarize or interpret."""

SUPPORTED_FORMATS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


class ParseResult(NamedTuple):
    text: str
    tokens: dict


def parse_contract_image(image_path: str) -> ParseResult:
    """Parse a contract image and return extracted text using GPT-4o Vision.

    Args:
        image_path: Absolute or relative path to a JPEG or PNG image.

    Returns:
        ParseResult with text (extracted contract text) and tokens (API usage dict).

    Raises:
        FileNotFoundError: If the image file does not exist.
        ValueError: If the file format is not JPEG or PNG.
        RuntimeError: If the OpenAI API call fails (timeout, rate limit, or API error).
    """
    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported file format: '{ext}'. Must be one of {list(SUPPORTED_FORMATS.keys())}"
        )

    mime_type = SUPPORTED_FORMATS[ext]

    with open(path, "rb") as f:
        image_b64 = base64.b64encode(f.read()).decode("utf-8")

    try:
        client = openai.OpenAI()
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_b64}"
                            }
                        },
                        {
                            "type": "text",
                            "text": VISION_PROMPT
                        }
                    ]
                }
            ],
            max_tokens=4096
        )
    except openai.APITimeoutError as e:
        raise RuntimeError(f"OpenAI API request timed out: {e}") from e
    except openai.RateLimitError as e:
        raise RuntimeError(f"OpenAI API rate limit exceeded: {e}") from e
    except openai.APIError as e:
        raise RuntimeError(f"OpenAI API error: {e}") from e

    return ParseResult(
        text=response.choices[0].message.content,
        tokens={
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens,
        }
    )
