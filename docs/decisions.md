# Technical Decision Log

Record of architectural and technical decisions made during development, with justification.

---

## D1 — LangChain LCEL over AgentExecutor or LangGraph

**Decision:** Use LangChain Expression Language (LCEL) with `ChatPromptTemplate | ChatOpenAI | OutputParser` chains inside agent classes.

**Rejected alternatives:**
- `AgentExecutor` — deprecated in LangChain v0.1+, no longer the recommended pattern
- LangGraph — current standard for agents with cycles/tool-calling loops, but overkill for a linear pipeline with no conditional branching

**Why LCEL:** It is the current LangChain standard (2024–2025) for composing LLM pipelines. Clean, readable, Pythonic. Satisfies the course requirement of using LangChain without unnecessary complexity. The `|` operator composition is idiomatic LangChain today.

---

## D2 — Langfuse SDK direct (manual spans) over LangfuseCallbackHandler

**Decision:** Use Langfuse SDK directly to create manual spans for each pipeline stage.

**Rejected alternative:** `LangfuseCallbackHandler` — passes as a LangChain callback and captures calls automatically, but surrenders control over span hierarchy and metadata.

**Why manual spans:** The evaluation rubric explicitly requires "a clear span hierarchy with inputs, outputs, and metrics for each pipeline stage." With manual spans we construct exactly the required structure:
```
contract-analysis
  ├── parse_original_contract
  ├── parse_amendment_contract
  ├── contextualization_agent
  └── extraction_agent
```
Each span carries custom metadata (tokens, latency, file paths) that the automatic handler may not expose in the same structured way.

---

## D3 — Functional pipeline with agent classes (Approach A)

**Decision:** `main.py` orchestrates a sequential pipeline. Each agent is a Python class with its own LCEL chain. No framework-level chaining between agents.

**Rejected alternatives:**
- `SequentialChain` (LangChain legacy) — deprecated, opaque internals, difficult to instrument with manual Langfuse spans
- LangGraph with two nodes — adds 200+ lines of boilerplate (StateGraph, MessagesState, node wiring) for a pipeline that has no cycles, no conditional edges, and no shared mutable state

**Why Approach A:** The clearest separation of concerns. Each class has one responsibility. The pipeline flow in `main.py` is readable top-to-bottom. Manual Langfuse spans map 1:1 to pipeline stages. Easy to explain and demo in a live defense.

---

## D5 — Langfuse v4 context-manager API over v2 imperative API

**Decision:** Use `langfuse.start_as_current_observation()` context managers (v4 pattern) instead of `langfuse.trace()` / `trace.span()` / `span.end()` (v2 pattern).

**Why:** `langfuse==4.0.6` was installed (the latest available). Langfuse v4 is a full rewrite on OpenTelemetry — the v2 imperative API is gone. The v4 context-manager pattern produces the identical trace hierarchy in the dashboard:
```
contract-analysis (root observation)
  ├── parse_original_contract
  ├── parse_amendment_contract
  ├── contextualization_agent
  └── extraction_agent
```
The key API changes: `host=` → `base_url=`, `.trace()` → `.start_as_current_observation()`, `.span()` → nested context manager, `.end(output=)` → `.update(output=)`.

---

## D4 — Use all 3 test image pairs

**Decision:** Copy all 3 available contract pairs (6 images) to `data/test_contracts/`.

**Why:** The minimum requirement is 2 pairs. Having 3 pairs provides richer demo coverage for the live defense at zero additional effort, since the images were already provided as course examples.
