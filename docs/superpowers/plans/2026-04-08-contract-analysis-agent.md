# Contract Analysis Agent — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a multi-agent pipeline that reads two scanned contract images (original + amendment), extracts text via GPT-4o Vision, and produces a validated JSON output identifying all legal changes.

**Architecture:** `main.py` orchestrates a sequential pipeline: image parsing × 2 → ContextualizationAgent → ExtractionAgent → Pydantic validation. Each agent is a class with an internal LCEL chain (`ChatPromptTemplate | ChatOpenAI | OutputParser`). Langfuse wraps each stage with manual spans.

**Tech Stack:** Python 3.11+, `openai` ≥1.0, `langchain-core`, `langchain-openai`, `pydantic` v2, `langfuse` v2, `python-dotenv`, `pytest`

---

## File Map

| File | Action | Responsibility |
|------|--------|---------------|
| `requirements.txt` | Create | Pinned dependencies |
| `.env.example` | Create | Env var template |
| `src/__init__.py` | Create | Package marker |
| `src/agents/__init__.py` | Create | Package marker |
| `src/models.py` | Create | `ContractChangeOutput` Pydantic model |
| `src/image_parser.py` | Create | `parse_contract_image()` — base64 encode + GPT-4o Vision call |
| `src/agents/contextualization_agent.py` | Create | `ContextualizationAgent` — LCEL chain, section mapping |
| `src/agents/extraction_agent.py` | Create | `ExtractionAgent` — LCEL chain with structured output |
| `src/main.py` | Create | CLI entry point, Langfuse trace, pipeline orchestration |
| `tests/__init__.py` | Create | Package marker |
| `tests/test_models.py` | Create | Pydantic model validation tests |
| `tests/test_image_parser.py` | Create | Image parser unit tests (mocked OpenAI) |
| `tests/test_contextualization_agent.py` | Create | Agent unit tests (mocked chain) |
| `tests/test_extraction_agent.py` | Create | Agent unit tests (mocked chain) |
| `data/test_contracts/README.md` | Create | Describes test image pairs |
| `README.md` | Create | Full project documentation |

---

## Task 1: Project setup

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `src/__init__.py`
- Create: `src/agents/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create `requirements.txt`**

```
openai>=1.30.0
langchain-core>=0.2.0
langchain-openai>=0.1.0
pydantic>=2.0.0
langfuse>=2.0.0
python-dotenv>=1.0.0
pytest>=8.0.0
pytest-mock>=3.14.0
```

- [ ] **Step 2: Create `.env.example`**

```
OPENAI_API_KEY=sk-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://us.cloud.langfuse.com
```

- [ ] **Step 3: Create package markers and install dependencies**

Create `src/__init__.py`, `src/agents/__init__.py`, `tests/__init__.py` — all empty files.

```bash
touch src/__init__.py src/agents/__init__.py tests/__init__.py
pip install -r requirements.txt
```

Expected: all packages install without errors.

- [ ] **Step 4: Commit**

```bash
git init
git add requirements.txt .env.example src/__init__.py src/agents/__init__.py tests/__init__.py
git commit -m "[CHORE](setup): initialize project structure and dependencies"
```

---

## Task 2: Pydantic model

**Files:**
- Create: `src/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Write the failing test**

`tests/test_models.py`:
```python
import pytest
from pydantic import ValidationError
from src.models import ContractChangeOutput


def test_valid_output():
    data = {
        "sections_changed": ["Section 3.1", "Section 5"],
        "topics_touched": ["payment terms", "termination"],
        "summary_of_the_change": "Payment period extended from 30 to 60 days."
    }
    result = ContractChangeOutput.model_validate(data)
    assert result.sections_changed == ["Section 3.1", "Section 5"]
    assert result.topics_touched == ["payment terms", "termination"]
    assert result.summary_of_the_change == "Payment period extended from 30 to 60 days."


def test_missing_field_raises():
    with pytest.raises(ValidationError):
        ContractChangeOutput.model_validate({
            "sections_changed": ["Section 1"],
            "topics_touched": ["liability"]
            # missing summary_of_the_change
        })


def test_wrong_type_raises():
    with pytest.raises(ValidationError):
        ContractChangeOutput.model_validate({
            "sections_changed": "not a list",
            "topics_touched": ["liability"],
            "summary_of_the_change": "Some change."
        })
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_models.py -v
```

Expected: `FAILED` — `ModuleNotFoundError: No module named 'src.models'`

- [ ] **Step 3: Write minimal implementation**

`src/models.py`:
```python
from typing import List
from pydantic import BaseModel, Field


class ContractChangeOutput(BaseModel):
    sections_changed: List[str] = Field(
        description="Identifiers of contract sections that were modified."
    )
    topics_touched: List[str] = Field(
        description="Legal or commercial categories affected by the changes."
    )
    summary_of_the_change: str = Field(
        description="Detailed narrative description of all changes introduced by the amendment."
    )
```

- [ ] **Step 4: Run tests and verify they pass**

```bash
pytest tests/test_models.py -v
```

Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git add src/models.py tests/test_models.py
git commit -m "[FEAT](models): add ContractChangeOutput Pydantic model"
```

---

## Task 3: Image parser

**Files:**
- Create: `src/image_parser.py`
- Create: `tests/test_image_parser.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_image_parser.py`:
```python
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

    with patch("src.image_parser.openai.OpenAI") as mock_openai_class:
        mock_client = MagicMock()
        mock_openai_class.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response

        result = parse_contract_image(str(fake_image))

    assert result == "EXTRACTED CONTRACT TEXT"


def test_sends_base64_image(tmp_path):
    fake_image = tmp_path / "contract.png"
    content = b"png image bytes"
    fake_image.write_bytes(content)

    mock_response = MagicMock()
    mock_response.choices[0].message.content = "TEXT"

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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_image_parser.py -v
```

Expected: `FAILED` — `ModuleNotFoundError: No module named 'src.image_parser'`

- [ ] **Step 3: Write minimal implementation**

`src/image_parser.py`:
```python
import base64
import openai
from pathlib import Path

VISION_PROMPT = """You are a precise legal document reader.
Extract ALL text from this contract image faithfully, preserving:
- Section numbers and headings (e.g. "CLAUSE 3.1 Payment Terms")
- Paragraph structure and numbering
- Tables, dates, names, and numeric values exactly as written
- Any handwritten annotations or stamps visible

Return ONLY the extracted text. Do not summarize or interpret."""

SUPPORTED_FORMATS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


def parse_contract_image(image_path: str) -> str:
    """Parse a contract image and return extracted text using GPT-4o Vision.

    Args:
        image_path: Absolute or relative path to a JPEG or PNG image.

    Returns:
        Extracted text content of the contract.

    Raises:
        FileNotFoundError: If the image file does not exist.
        ValueError: If the file format is not JPEG or PNG.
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
    return response.choices[0].message.content
```

- [ ] **Step 4: Run tests and verify they pass**

```bash
pytest tests/test_image_parser.py -v
```

Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add src/image_parser.py tests/test_image_parser.py
git commit -m "[FEAT](parser): add parse_contract_image with GPT-4o Vision"
```

---

## Task 4: Contextualization Agent

**Files:**
- Create: `src/agents/contextualization_agent.py`
- Create: `tests/test_contextualization_agent.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_contextualization_agent.py`:
```python
from unittest.mock import MagicMock, patch
from src.agents.contextualization_agent import ContextualizationAgent


def test_run_returns_string():
    agent = ContextualizationAgent()
    with patch.object(agent, "chain") as mock_chain:
        mock_chain.invoke.return_value = "CONTEXT MAP OUTPUT"
        result = agent.run("original text", "amendment text")
    assert result == "CONTEXT MAP OUTPUT"


def test_run_passes_both_texts_to_chain():
    agent = ContextualizationAgent()
    with patch.object(agent, "chain") as mock_chain:
        mock_chain.invoke.return_value = "output"
        agent.run("orig", "amend")
    call_args = mock_chain.invoke.call_args[0][0]
    assert "orig" in call_args["original"]
    assert "amend" in call_args["amendment"]


def test_chain_is_built_on_init():
    agent = ContextualizationAgent()
    assert agent.chain is not None
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_contextualization_agent.py -v
```

Expected: `FAILED` — `ModuleNotFoundError: No module named 'src.agents.contextualization_agent'`

- [ ] **Step 3: Write minimal implementation**

`src/agents/contextualization_agent.py`:
```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

SYSTEM_PROMPT = """You are a Senior Legal Analyst specializing in contract comparison.

Your task is to build a CONTEXT MAP by analyzing two contract versions side by side.

For each section in both documents, produce:
1. Section identifier and title from the original
2. Corresponding section in the amendment (if it exists)
3. One-line description of the block's legal purpose
4. Whether the section appears: PRESENT IN BOTH / ONLY IN ORIGINAL / ONLY IN AMENDMENT

Do NOT extract specific changes yet — only map the structure.
Format your output as a structured list. Be precise and exhaustive."""

HUMAN_TEMPLATE = """ORIGINAL CONTRACT:
{original}

---

AMENDMENT:
{amendment}

Produce the complete context map now."""


class ContextualizationAgent:
    """Analyzes both contract texts and builds a structural context map.

    This agent does NOT identify changes — it only maps section
    correspondences and block purposes as input for the ExtractionAgent.
    """

    def __init__(self):
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            ("human", HUMAN_TEMPLATE),
        ])
        self.chain = prompt | llm | StrOutputParser()

    def run(self, original: str, amendment: str) -> str:
        """Build a structural context map from both contract texts.

        Args:
            original: Full text of the original contract.
            amendment: Full text of the amendment.

        Returns:
            Structured text mapping sections, correspondences, and purposes.
        """
        return self.chain.invoke({
            "original": original,
            "amendment": amendment,
        })
```

- [ ] **Step 4: Run tests and verify they pass**

```bash
pytest tests/test_contextualization_agent.py -v
```

Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git add src/agents/contextualization_agent.py tests/test_contextualization_agent.py
git commit -m "[FEAT](agents): add ContextualizationAgent with LCEL chain"
```

---

## Task 5: Extraction Agent

**Files:**
- Create: `src/agents/extraction_agent.py`
- Create: `tests/test_extraction_agent.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_extraction_agent.py`:
```python
from unittest.mock import MagicMock, patch
from src.agents.extraction_agent import ExtractionAgent
from src.models import ContractChangeOutput


def _make_valid_output():
    return ContractChangeOutput(
        sections_changed=["Section 3.1"],
        topics_touched=["payment terms"],
        summary_of_the_change="Payment period extended from 30 to 60 days."
    )


def test_run_returns_contract_change_output():
    agent = ExtractionAgent()
    with patch.object(agent, "chain") as mock_chain:
        mock_chain.invoke.return_value = _make_valid_output()
        result = agent.run("context map", "original text", "amendment text")
    assert isinstance(result, ContractChangeOutput)


def test_run_passes_all_three_inputs_to_chain():
    agent = ExtractionAgent()
    with patch.object(agent, "chain") as mock_chain:
        mock_chain.invoke.return_value = _make_valid_output()
        agent.run("ctx", "orig", "amend")
    call_args = mock_chain.invoke.call_args[0][0]
    assert "ctx" in call_args["context"]
    assert "orig" in call_args["original"]
    assert "amend" in call_args["amendment"]


def test_chain_is_built_on_init():
    agent = ExtractionAgent()
    assert agent.chain is not None
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_extraction_agent.py -v
```

Expected: `FAILED` — `ModuleNotFoundError: No module named 'src.agents.extraction_agent'`

- [ ] **Step 3: Write minimal implementation**

`src/agents/extraction_agent.py`:
```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from src.models import ContractChangeOutput

SYSTEM_PROMPT = """You are a Legal Auditor specializing in contract amendment analysis.

You will receive:
1. A CONTEXT MAP describing section structure of both documents
2. The ORIGINAL CONTRACT text
3. The AMENDMENT text

Your job is to identify EVERY change introduced by the amendment and classify each as:
- ADDITION: new content not present in the original
- DELETION: content removed from the original
- MODIFICATION: existing content that was altered

For each change, reference the exact section identifier.

Return a structured JSON with:
- sections_changed: list of section identifiers that were modified
- topics_touched: list of legal/commercial categories affected (e.g. "payment terms", "liability", "termination", "governing law")
- summary_of_the_change: a detailed paragraph describing all changes in plain language

Be exhaustive. Do not omit any change, however minor."""

HUMAN_TEMPLATE = """CONTEXT MAP:
{context}

---

ORIGINAL CONTRACT:
{original}

---

AMENDMENT:
{amendment}

Produce the structured change analysis now."""


class ExtractionAgent:
    """Identifies, isolates, and describes every change introduced by the amendment.

    Uses structured output to return a validated ContractChangeOutput directly.
    """

    def __init__(self):
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
        structured_llm = llm.with_structured_output(ContractChangeOutput)
        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            ("human", HUMAN_TEMPLATE),
        ])
        self.chain = prompt | structured_llm

    def run(self, context: str, original: str, amendment: str) -> ContractChangeOutput:
        """Extract all changes from amendment compared to original.

        Args:
            context: Context map produced by ContextualizationAgent.
            original: Full text of the original contract.
            amendment: Full text of the amendment.

        Returns:
            Validated ContractChangeOutput with sections_changed,
            topics_touched, and summary_of_the_change.
        """
        return self.chain.invoke({
            "context": context,
            "original": original,
            "amendment": amendment,
        })
```

- [ ] **Step 4: Run tests and verify they pass**

```bash
pytest tests/test_extraction_agent.py -v
```

Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git add src/agents/extraction_agent.py tests/test_extraction_agent.py
git commit -m "[FEAT](agents): add ExtractionAgent with structured output"
```

---

## Task 6: Main pipeline with Langfuse instrumentation

**Files:**
- Create: `src/main.py`
- Create: `.env` (from `.env.example`, filled with real keys)

- [ ] **Step 1: Create `.env` with real credentials**

```
OPENAI_API_KEY=<your OpenAI key>
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://us.cloud.langfuse.com
```

Verify `.env` is in `.gitignore`:
```bash
echo ".env" >> .gitignore
git add .gitignore
```

- [ ] **Step 2: Write `src/main.py`**

`src/main.py`:
```python
import argparse
import json
import os
import time

from dotenv import load_dotenv
from langfuse import Langfuse
from pydantic import ValidationError

from src.image_parser import parse_contract_image
from src.agents.contextualization_agent import ContextualizationAgent
from src.agents.extraction_agent import ExtractionAgent
from src.models import ContractChangeOutput

load_dotenv()


def run_pipeline(original_path: str, amendment_path: str) -> ContractChangeOutput:
    """Execute the full contract comparison pipeline.

    Args:
        original_path: Path to the original contract image.
        amendment_path: Path to the amendment image.

    Returns:
        Validated ContractChangeOutput with all identified changes.
    """
    langfuse = Langfuse(
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
        secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
        host=os.getenv("LANGFUSE_BASE_URL"),
    )

    trace = langfuse.trace(
        name="contract-analysis",
        input={"original_path": original_path, "amendment_path": amendment_path},
    )

    try:
        # --- Step 1: Parse original contract ---
        span_original = trace.span(
            name="parse_original_contract",
            input={"path": original_path},
        )
        t0 = time.time()
        original_text = parse_contract_image(original_path)
        span_original.end(
            output={"text_preview": original_text[:300]},
            metadata={"latency_ms": round((time.time() - t0) * 1000)},
        )

        # --- Step 2: Parse amendment ---
        span_amendment = trace.span(
            name="parse_amendment_contract",
            input={"path": amendment_path},
        )
        t0 = time.time()
        amendment_text = parse_contract_image(amendment_path)
        span_amendment.end(
            output={"text_preview": amendment_text[:300]},
            metadata={"latency_ms": round((time.time() - t0) * 1000)},
        )

        # --- Step 3: Contextualization agent ---
        span_ctx = trace.span(
            name="contextualization_agent",
            input={"original_length": len(original_text), "amendment_length": len(amendment_text)},
        )
        t0 = time.time()
        context_map = ContextualizationAgent().run(original_text, amendment_text)
        span_ctx.end(
            output={"context_map_preview": context_map[:500]},
            metadata={"latency_ms": round((time.time() - t0) * 1000)},
        )

        # --- Step 4: Extraction agent ---
        span_ext = trace.span(
            name="extraction_agent",
            input={"context_map_length": len(context_map)},
        )
        t0 = time.time()
        result: ContractChangeOutput = ExtractionAgent().run(context_map, original_text, amendment_text)
        span_ext.end(
            output=result.model_dump(),
            metadata={"latency_ms": round((time.time() - t0) * 1000)},
        )

        trace.update(output=result.model_dump())
        return result

    except (FileNotFoundError, ValueError) as e:
        trace.update(output={"error": str(e)}, metadata={"status": "error"})
        raise
    except ValidationError as e:
        trace.update(output={"error": "Pydantic validation failed", "details": str(e)}, metadata={"status": "error"})
        raise RuntimeError(f"Output validation failed: {e}") from e
    finally:
        langfuse.flush()


def main():
    parser = argparse.ArgumentParser(
        description="Compare a contract with its amendment and extract all legal changes."
    )
    parser.add_argument("original", help="Path to the original contract image (JPEG/PNG)")
    parser.add_argument("amendment", help="Path to the amendment image (JPEG/PNG)")
    args = parser.parse_args()

    print(f"\n Analyzing contracts...")
    print(f"  Original : {args.original}")
    print(f"  Amendment: {args.amendment}\n")

    result = run_pipeline(args.original, args.amendment)

    print(" Analysis complete. Result:\n")
    print(json.dumps(result.model_dump(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Smoke test with real images**

```bash
python -m src.main \
  data/test_contracts/documento_1__original.jpg \
  data/test_contracts/documento_1__enmienda.jpg
```

Expected: JSON output printed to stdout with `sections_changed`, `topics_touched`, `summary_of_the_change`.

Also verify in Langfuse dashboard (`https://us.cloud.langfuse.com`) that the trace `contract-analysis` appears with 4 child spans.

- [ ] **Step 4: Commit**

```bash
git add src/main.py .gitignore
git commit -m "[FEAT](main): add pipeline orchestration with Langfuse tracing"
```

---

## Task 7: Test data

**Files:**
- Create: `data/test_contracts/` directory with 6 images
- Create: `data/test_contracts/README.md`

- [ ] **Step 1: Create directory and copy images**

```bash
mkdir -p data/test_contracts
cp "lineamientos/documentos_ejemplo/Imágenes de ejemplo/documento_1__original.jpg" data/test_contracts/
cp "lineamientos/documentos_ejemplo/Imágenes de ejemplo/documento_1__enmienda.jpg" data/test_contracts/
cp "lineamientos/documentos_ejemplo/Imágenes de ejemplo/documento_2__original.jpg" data/test_contracts/
cp "lineamientos/documentos_ejemplo/Imágenes de ejemplo/documento_2__enmienda.jpg" data/test_contracts/
cp "lineamientos/documentos_ejemplo/Imágenes de ejemplo/documento_3__original.jpg" data/test_contracts/
cp "lineamientos/documentos_ejemplo/Imágenes de ejemplo/documento_3__enmienda.jpg" data/test_contracts/
```

- [ ] **Step 2: Create `data/test_contracts/README.md`**

```markdown
# Test Contracts

Three pairs of scanned contract images for testing the pipeline.

| Pair | Original | Amendment |
|------|----------|-----------|
| 1 | `documento_1__original.jpg` | `documento_1__enmienda.jpg` |
| 2 | `documento_2__original.jpg` | `documento_2__enmienda.jpg` |
| 3 | `documento_3__original.jpg` | `documento_3__enmienda.jpg` |

## Usage

```bash
python -m src.main data/test_contracts/documento_1__original.jpg data/test_contracts/documento_1__enmienda.jpg
```
```

- [ ] **Step 3: Commit**

```bash
git add data/test_contracts/
git commit -m "[CHORE](data): add 3 test contract image pairs"
```

---

## Task 8: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write `README.md`**

```markdown
# Autonomous Contract Comparison Agent

Multi-agent system that compares a scanned contract with its amendment and produces a structured JSON identifying all legal changes.

## Architecture

```
[Original Image] + [Amendment Image]
        │                  │
        ▼                  ▼
  parse_contract_image()  parse_contract_image()
       (GPT-4o Vision)
        │                  │
        └────────┬──────────┘
                 ▼
     ContextualizationAgent   ← maps section structure
                 │
                 ▼
     ExtractionAgent          ← identifies all changes
                 │
                 ▼
     ContractChangeOutput     ← Pydantic-validated JSON
```

All steps are traced in Langfuse with input/output/latency per span.

## Setup

1. Clone and install dependencies:
```bash
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill in your API keys:
```bash
cp .env.example .env
```

Required keys:
- `OPENAI_API_KEY` — OpenAI API key with GPT-4o access
- `LANGFUSE_PUBLIC_KEY` — Langfuse public key
- `LANGFUSE_SECRET_KEY` — Langfuse secret key
- `LANGFUSE_BASE_URL` — Langfuse host (e.g. `https://us.cloud.langfuse.com`)

## Usage

```bash
python -m src.main <path_to_original> <path_to_amendment>
```

Example:
```bash
python -m src.main data/test_contracts/documento_1__original.jpg data/test_contracts/documento_1__enmienda.jpg
```

### Output

```json
{
  "sections_changed": ["Section 3.1", "Section 7"],
  "topics_touched": ["payment terms", "termination"],
  "summary_of_the_change": "The amendment extends the payment period from 30 to 60 days and adds a 30-day notice requirement for early termination."
}
```

## Running tests

```bash
pytest tests/ -v
```

## Technical Decisions

See [`docs/decisions.md`](docs/decisions.md) for detailed reasoning behind each architectural choice.

## Observability

Every pipeline run generates a trace in Langfuse with the following hierarchy:

```
contract-analysis
  ├── parse_original_contract   (input: path, output: text preview, latency)
  ├── parse_amendment_contract  (input: path, output: text preview, latency)
  ├── contextualization_agent   (input: text lengths, output: context map preview)
  └── extraction_agent          (input: context length, output: full JSON result)
```
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "[DOCS](readme): add full project documentation"
```

---

## Task 9: Run full test suite

- [ ] **Step 1: Run all tests**

```bash
pytest tests/ -v
```

Expected: all tests pass (12 total across 4 test files).

- [ ] **Step 2: Run end-to-end with all 3 pairs**

```bash
python -m src.main data/test_contracts/documento_2__original.jpg data/test_contracts/documento_2__enmienda.jpg
python -m src.main data/test_contracts/documento_3__original.jpg data/test_contracts/documento_3__enmienda.jpg
```

Expected: valid JSON output for each pair, 3 traces visible in Langfuse dashboard.

- [ ] **Step 3: Final commit**

```bash
git add -A
git commit -m "[CHORE](project): final cleanup and full test verification"
```
