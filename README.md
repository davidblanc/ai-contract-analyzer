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

All steps are traced in Langfuse with input, output, latency, and token counts per span.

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
  ├── parse_original_contract   (input: path, output: text preview, latency_ms, tokens)
  ├── parse_amendment_contract  (input: path, output: text preview, latency_ms, tokens)
  ├── contextualization_agent   (input: text lengths, output: context map preview, latency_ms)
  └── extraction_agent          (input: context length, output: full JSON result, latency_ms)
```
