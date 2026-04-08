# Design Spec: Autonomous Contract Comparison Agent
**Date:** 2026-04-08  
**Status:** Approved

---

## Context

LegalMove processes thousands of contract amendments per month. The compliance team spends 40+ hours/week manually comparing original contracts with amendments. This system automates that process using multimodal AI and a two-agent pipeline.

---

## Architecture

### Approach Selected: Functional pipeline with agent classes (LCEL)

Each agent is a Python class with an internal LCEL chain (`ChatPromptTemplate | ChatOpenAI | OutputParser`). `main.py` orchestrates the full pipeline sequentially. Langfuse wraps each stage with manual spans.

**Rejected alternatives:**
- `SequentialChain` — deprecated LangChain v0.0.x pattern, opaque, hard to instrument
- LangGraph — overkill for a linear pipeline with no cycles or conditional branching

---

## File Structure

```
PI/
├── src/
│   ├── main.py                          # Entry point, orchestrates pipeline
│   ├── image_parser.py                  # parse_contract_image() with GPT-4o Vision
│   ├── models.py                        # ContractChangeOutput (Pydantic)
│   └── agents/
│       ├── contextualization_agent.py   # ContextualizationAgent (LCEL chain)
│       └── extraction_agent.py          # ExtractionAgent (LCEL chain)
├── data/
│   └── test_contracts/
│       ├── README.md
│       └── [3 pairs of original + amendment images]
├── docs/
│   ├── decisions.md
│   └── superpowers/specs/
├── .env
├── .env.example
├── requirements.txt
└── README.md
```

---

## Data Flow

```
[original image] + [amendment image]
        │                  │
        ▼                  ▼
  parse_contract_image()  parse_contract_image()
  GPT-4o Vision + base64 encoding
        │                  │
        └────────┬──────────┘
                 ▼
     ContextualizationAgent.run(original_text, amendment_text)
     → structured text: section map, correspondences, block purposes
                 │
                 ▼
     ExtractionAgent.run(context_map, original_text, amendment_text)
     → JSON: sections_changed, topics_touched, summary_of_the_change
                 │
                 ▼
     ContractChangeOutput.model_validate(json)
     → validated Pydantic output
```

### Langfuse trace hierarchy
```
trace: contract-analysis
  span: parse_original_contract   ← input: path, output: text, tokens, latency
  span: parse_amendment_contract  ← input: path, output: text, tokens, latency
  span: contextualization_agent   ← input: both texts, output: context map
  span: extraction_agent          ← input: context map + texts, output: JSON
```

---

## Component Details

### `image_parser.py`
- `parse_contract_image(image_path: str) -> str`
- Validates file exists and is JPEG/PNG
- Encodes to base64, calls `openai.chat.completions.create` with `gpt-4o`
- Image passed as `image_url` data URI in message content
- Prompt instructs faithful text extraction preserving section hierarchy
- Raises typed exceptions: `FileNotFoundError`, `ValueError` (invalid format), propagates `OpenAIError`

### `agents/contextualization_agent.py`
- Class `ContextualizationAgent`
- `__init__`: builds LCEL chain → `ChatPromptTemplate | ChatOpenAI | StrOutputParser`
- System prompt: "Senior Legal Analyst" — maps comparative structure, identifies section correspondences and block purposes
- Does NOT extract changes — only builds the context map
- `run(original: str, amendment: str) -> str`

### `agents/extraction_agent.py`
- Class `ExtractionAgent`
- `__init__`: builds LCEL chain using `ChatOpenAI(...).with_structured_output(ContractChangeOutput)` for structured output
- System prompt: "Legal Auditor" — identifies additions, deletions, modifications
- `run(context: str, original: str, amendment: str) -> ContractChangeOutput`

### `models.py`
```python
class ContractChangeOutput(BaseModel):
    sections_changed: List[str]   # identifiers of modified sections
    topics_touched: List[str]     # legal/commercial categories affected
    summary_of_the_change: str    # detailed description of all changes
```

### `main.py`
- Accepts two image paths as CLI arguments (`argparse`)
- Initializes Langfuse client and root trace
- Calls `parse_contract_image()` × 2 with child spans
- Runs `ContextualizationAgent` with child span
- Runs `ExtractionAgent` with child span
- Validates output with Pydantic
- Prints final JSON result
- Flushes Langfuse trace on exit

---

## Error Handling

- File validation before API calls (fail fast)
- `try/except` around each agent call with descriptive messages
- Pydantic `ValidationError` caught and re-raised with context
- Langfuse spans marked with error status on failure

---

## Tech Stack

| Component | Library | Version target |
|-----------|---------|----------------|
| LLM + Vision | `openai` | ≥1.0 |
| Agent chains | `langchain-core`, `langchain-openai` | latest |
| Validation | `pydantic` | v2 |
| Observability | `langfuse` | v2 |
| Env management | `python-dotenv` | latest |

---

## Test Data

3 pairs of scanned contract images (original + amendment) located in `data/test_contracts/`. Sourced from course-provided example documents.
