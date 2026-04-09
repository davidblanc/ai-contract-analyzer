# Registro de Decisiones Técnicas

Registro de decisiones arquitectónicas y técnicas tomadas durante el desarrollo, con su justificación.

---

## D1 — LangChain LCEL en lugar de AgentExecutor o LangGraph

**Decisión:** Usar LangChain Expression Language (LCEL) con cadenas `ChatPromptTemplate | ChatOpenAI | OutputParser` dentro de las clases de agente.

**Alternativas descartadas:**
- `AgentExecutor` — deprecado en LangChain v0.1+, ya no es el patrón recomendado
- LangGraph — estándar actual para agentes con ciclos o llamadas a herramientas, pero excesivo para un pipeline lineal sin bifurcaciones condicionales

**Por qué LCEL:** Es el estándar vigente de LangChain (2024–2025) para componer pipelines de LLMs. Limpio, legible y pytónico. Cumple el requisito del curso de usar LangChain sin complejidad innecesaria. La composición con el operador `|` es la forma idiomática de LangChain hoy.

---

## D2 — SDK de Langfuse directo (spans manuales) en lugar de LangfuseCallbackHandler

**Decisión:** Usar el SDK de Langfuse directamente para crear spans manuales en cada etapa del pipeline.

**Alternativa descartada:** `LangfuseCallbackHandler` — se pasa como callback de LangChain y captura las llamadas automáticamente, pero cede el control sobre la jerarquía de spans y los metadatos.

**Por qué spans manuales:** La rúbrica de evaluación requiere explícitamente "una jerarquía clara de spans con inputs, outputs y métricas para cada etapa del pipeline". Con spans manuales construimos exactamente la estructura requerida:
```
contract-analysis
  ├── parse_original_contract
  ├── parse_amendment_contract
  ├── contextualization_agent
  └── extraction_agent
```
Cada span lleva metadatos personalizados (tokens, latencia, rutas de archivos) que el handler automático podría no exponer de la misma forma estructurada.

---

## D3 — Pipeline funcional con clases de agente (Approach A)

**Decisión:** `main.py` orquesta un pipeline secuencial. Cada agente es una clase Python con su propia cadena LCEL. Sin encadenamiento a nivel de framework entre agentes.

**Alternativas descartadas:**
- `SequentialChain` (LangChain legacy) — deprecado, internos opacos, difícil de instrumentar con spans manuales de Langfuse
- LangGraph con dos nodos — agrega más de 200 líneas de boilerplate (StateGraph, MessagesState, cableado de nodos) para un pipeline sin ciclos, sin aristas condicionales y sin estado mutable compartido

**Por qué Approach A:** La separación de responsabilidades más clara. Cada clase tiene una sola responsabilidad. El flujo del pipeline en `main.py` es legible de arriba a abajo. Los spans manuales de Langfuse se mapean 1:1 con las etapas del pipeline. Fácil de explicar y demostrar en la defensa en vivo.

---

## D4 — Usar los 3 pares de imágenes de prueba

**Decisión:** Copiar los 3 pares de contratos disponibles (6 imágenes) a `data/test_contracts/`.

**Por qué:** El requisito mínimo es 2 pares. Tener 3 pares ofrece una cobertura de demo más rica para la defensa en vivo sin esfuerzo adicional, ya que las imágenes ya fueron provistas como ejemplos del curso.

---

## D5 — API de Langfuse v4 con context managers en lugar de API imperativa v2

**Decisión:** Usar context managers `langfuse.start_as_current_observation()` (patrón v4) en lugar de `langfuse.trace()` / `trace.span()` / `span.end()` (patrón v2).

**Por qué:** Se instaló `langfuse==4.0.6` (la última versión disponible). Langfuse v4 es una reescritura completa sobre OpenTelemetry — la API imperativa v2 fue eliminada. El patrón de context managers de v4 produce la misma jerarquía de trazas en el dashboard:
```
contract-analysis (observación raíz)
  ├── parse_original_contract
  ├── parse_amendment_contract
  ├── contextualization_agent
  └── extraction_agent
```
Cambios clave en la API: `host=` → `base_url=`, `.trace()` → `.start_as_current_observation()`, `.span()` → context manager anidado, `.end(output=)` → `.update(output=)`.

---

## D6 — NamedTuple ParseResult para propagar conteo de tokens

**Decisión:** `parse_contract_image()` retorna `ParseResult(text, tokens)` en lugar de `str`.

**Alternativa descartada:** Retornar solo el texto y perder los datos de `response.usage`.

**Por qué:** La rúbrica de evaluación requiere explícitamente "tokens u otra metadata disponible" en los spans de Langfuse. La respuesta de la API de OpenAI incluye `prompt_tokens`, `completion_tokens` y `total_tokens` en `response.usage`. El `NamedTuple` es la forma más limpia de retornar múltiples valores sin romper la legibilidad del código.

---

## D7 — Manejo tipado de errores de API de OpenAI

**Decisión:** Capturar `openai.APITimeoutError`, `openai.RateLimitError` y `openai.APIError` en `parse_contract_image()` y relanzarlos como `RuntimeError` con mensajes descriptivos.

**Por qué:** La rúbrica evalúa "manejo robusto de errores de API (timeouts, límites de tokens)". Errores genéricos sin captura producen stack traces incomprensibles. Los tres tipos cubren los casos de falla más comunes en producción: timeout de red, rate limit y error genérico de la API.

---

## D8 — Validación Pydantic explícita con model_validate()

**Decisión:** Agregar `ContractChangeOutput.model_validate(result.model_dump())` en `main.py` después de que `ExtractionAgent` retorna el resultado.

**Alternativa descartada:** Confiar únicamente en `with_structured_output()` de LangChain, que valida internamente pero de forma invisible.

**Por qué:** La rúbrica requiere que la validación sea visible: "se valida utilizando Pydantic (mediante `model_validate()` o structured outputs)". Aunque `with_structured_output()` ya garantiza el schema, la validación explícita hace que la intención sea obvia para cualquier evaluador que lea el código, y agrega una segunda capa de seguridad.
