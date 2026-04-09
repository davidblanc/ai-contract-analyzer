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

## D4 — Use all 3 test image pairs

**Decision:** Copy all 3 available contract pairs (6 images) to `data/test_contracts/`.

**Why:** The minimum requirement is 2 pairs. Having 3 pairs provides richer demo coverage for the live defense at zero additional effort, since the images were already provided as course examples.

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

## D6 — ParseResult NamedTuple para propagar token counts

**Decision:** `parse_contract_image()` retorna `ParseResult(text, tokens)` en lugar de `str`.

**Rejected alternative:** Retornar solo el texto y perder los datos de `response.usage`.

**Why:** La rúbrica de evaluación requiere explícitamente "tokens u otra metadata disponible" en los spans de Langfuse. La respuesta de la API OpenAI incluye `prompt_tokens`, `completion_tokens` y `total_tokens` en `response.usage`. El `NamedTuple` es la forma más limpia de retornar múltiples valores sin romper la legibilidad del código.

---

## D7 — Manejo tipado de errores de API OpenAI

**Decision:** Capturar `openai.APITimeoutError`, `openai.RateLimitError`, `openai.APIError` en `parse_contract_image()` y re-lanzar como `RuntimeError` con mensajes descriptivos.

**Why:** La rúbrica evalúa "manejo robusto de errores de API (timeouts, límites de tokens)". Errores genéricos sin catch producen stack traces incomprensibles. Los tres tipos cubren los casos de falla más comunes en producción: timeout de red, rate limit y error genérico de la API.

---

## D8 — Validación Pydantic explícita con model_validate()

**Decision:** Agregar `ContractChangeOutput.model_validate(result.model_dump())` en `main.py` después de que `ExtractionAgent` retorna el resultado.

**Rejected alternative:** Confiar únicamente en `with_structured_output()` de LangChain, que valida internamente pero de forma invisible.

**Why:** La rúbrica requiere que la validación sea visible: "se valida utilizando Pydantic (mediante `model_validate()` o structured outputs)". Aunque `with_structured_output()` ya garantiza el schema, la validación explícita hace que la intención sea obvia para cualquier evaluador que lea el código, y agrega una segunda capa de seguridad.
