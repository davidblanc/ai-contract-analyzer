# Agente Autónomo de Comparación de Contratos

Sistema multi-agente que procesa imágenes escaneadas de un contrato original y su enmienda, extrae el texto mediante IA de visión y produce un JSON estructurado y validado con todos los cambios legales identificados.

## Contexto

El equipo de Compliance de **LegalMove** dedica más de 40 horas semanales a comparar manualmente contratos con sus adendas. Este sistema automatiza ese proceso: recibe dos imágenes, las lee con GPT-4o Vision y orquesta dos agentes especializados que mapean la estructura del documento y extraen los cambios con precisión legal.

---

## Arquitectura

El pipeline es secuencial: cada etapa alimenta a la siguiente.

```
┌─────────────────────┐    ┌─────────────────────┐
│  Contrato Original  │    │  Enmienda/Adenda     │
│  (imagen JPEG/PNG)  │    │  (imagen JPEG/PNG)   │
└─────────┬───────────┘    └──────────┬───────────┘
          │                           │
          ▼                           ▼
┌─────────────────────────────────────────────────┐
│              parse_contract_image()             │
│         GPT-4o Vision + codificación base64     │
│     Extrae texto fiel preservando jerarquía     │
└─────────────────────┬───────────────────────────┘
                      │  texto original + texto enmienda
                      ▼
┌─────────────────────────────────────────────────┐
│           ContextualizationAgent                │
│  Rol: Analista Legal Senior (LCEL chain)        │
│  → Mapea secciones de ambos documentos          │
│  → Identifica correspondencias y propósitos     │
│  → NO extrae cambios (solo construye contexto)  │
└─────────────────────┬───────────────────────────┘
                      │  mapa contextual estructurado
                      ▼
┌─────────────────────────────────────────────────┐
│              ExtractionAgent                    │
│  Rol: Auditor Legal (LCEL + structured output)  │
│  → Identifica adiciones, eliminaciones,         │
│    modificaciones por sección                   │
│  → Produce JSON validado por Pydantic           │
└─────────────────────┬───────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────┐
│           ContractChangeOutput                  │
│  sections_changed: List[str]                    │
│  topics_touched:   List[str]                    │
│  summary_of_the_change: str                     │
└─────────────────────────────────────────────────┘
```

Cada etapa queda registrada en **Langfuse** con inputs, outputs, latencia y conteo de tokens.

---

## Stack Tecnológico

| Componente | Tecnología | Rol |
|------------|-----------|-----|
| Visión / LLM | GPT-4o (`openai`) | Parseo de imágenes y razonamiento legal |
| Orquestación | LangChain LCEL | Composición de pipelines de agentes |
| Validación | Pydantic v2 | Schema estricto del output final |
| Observabilidad | Langfuse v4 | Trazabilidad completa del workflow |
| Configuración | python-dotenv | Manejo seguro de variables de entorno |

---

## Estructura del Proyecto

```
PI/
├── src/
│   ├── main.py                          # Entry point CLI, orquesta el pipeline
│   ├── image_parser.py                  # parse_contract_image() con GPT-4o Vision
│   ├── models.py                        # ContractChangeOutput (Pydantic)
│   └── agents/
│       ├── contextualization_agent.py   # Agente 1: Analista Legal Senior
│       └── extraction_agent.py          # Agente 2: Auditor Legal
├── data/
│   └── test_contracts/                  # 3 pares de imágenes de prueba
├── tests/
│   ├── test_models.py
│   ├── test_image_parser.py
│   ├── test_contextualization_agent.py
│   └── test_extraction_agent.py
├── docs/
│   ├── decisions.md                     # Registro de decisiones técnicas
│   └── test-cases.md                    # Casos de prueba con cambios esperados
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Crear y activar entorno virtual

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar variables de entorno

```bash
cp .env.example .env
```

Completar `.env` con las credenciales reales (el `.venv/` ya está en `.gitignore` y no se commitea):


```
OPENAI_API_KEY=sk-...           # API key de OpenAI con acceso a GPT-4o
LANGFUSE_PUBLIC_KEY=pk-lf-...   # Clave pública de Langfuse
LANGFUSE_SECRET_KEY=sk-lf-...   # Clave secreta de Langfuse
LANGFUSE_BASE_URL=https://us.cloud.langfuse.com
```

---

## Uso

```bash
python -m src.main <ruta_original> <ruta_enmienda>
```

### Ejemplos

```bash
# Par 1 — Contrato de Licencia de Software
python -m src.main data/test_contracts/documento_1__original.jpg data/test_contracts/documento_1__enmienda.jpg

# Par 2 — Contrato de Servicios de Consultoría
python -m src.main data/test_contracts/documento_2__original.jpg data/test_contracts/documento_2__enmienda.jpg

# Par 3 — Contrato de Servicio SaaS
python -m src.main data/test_contracts/documento_3__original.jpg data/test_contracts/documento_3__enmienda.jpg
```

### Output

```json
{
  "sections_changed": ["Plazo", "Pago", "Soporte", "Terminación", "Protección de Datos"],
  "topics_touched": ["contract duration", "payment terms", "technical support", "termination", "data protection"],
  "summary_of_the_change": "La enmienda extiende el plazo de 12 a 24 meses, incrementa la tarifa anual de USD 12.000 a USD 15.000, agrega soporte por chat, extiende el período de notificación de terminación de 30 a 60 días e incorpora una nueva cláusula de Protección de Datos."
}
```

---

## Tests

```bash
pytest tests/ -v
```

**14 tests** cubren: validación del modelo Pydantic, parseo de imágenes (con mocks de OpenAI), y ambos agentes (con mocks de la chain LCEL).

---

## Observabilidad (Langfuse)

Cada ejecución genera una traza en Langfuse con jerarquía de spans:

```
contract-analysis  (traza raíz)
  ├── parse_original_contract    → input: path | output: preview texto | latencia + tokens
  ├── parse_amendment_contract   → input: path | output: preview texto | latencia + tokens
  ├── contextualization_agent    → input: longitudes de texto | output: mapa contextual
  └── extraction_agent           → input: longitud mapa | output: JSON completo | latencia
```

Los spans de parseo registran `prompt_tokens`, `completion_tokens` y `total_tokens` directamente desde `response.usage` de la API de OpenAI.

---

## Decisiones Técnicas

| Decisión | Elección | Alternativa descartada |
|----------|----------|----------------------|
| Orquestación LangChain | LCEL (`prompt \| llm \| parser`) | `AgentExecutor` (deprecado) / LangGraph (overkill para pipeline lineal) |
| Instrumentación Langfuse | SDK directo con spans manuales | `LangfuseCallbackHandler` (sin control sobre jerarquía) |
| Estructura del pipeline | Clases de agente + `main.py` orquestador | `SequentialChain` (deprecado) |
| API de Langfuse | Context managers v4 (`start_as_current_observation`) | API imperativa v2 (eliminada en v4) |
| Retorno de `parse_contract_image` | `ParseResult(text, tokens)` NamedTuple | Solo `str` (pierde datos de `response.usage`) |
| Validación Pydantic | `with_structured_output()` + `model_validate()` explícito | Solo structured output (validación invisible) |

Ver [`docs/decisions.md`](docs/decisions.md) para la justificación completa de cada decisión.

---

## Casos de Prueba

Ver [`docs/test-cases.md`](docs/test-cases.md) para el detalle de cambios esperados por cada par de contratos.

| Par | Contrato | Cambios principales |
|-----|----------|---------------------|
| 1 | Licencia de Software | Plazo 12→24m, tarifa +$3k, soporte +chat, terminación 30→60d, nueva cláusula datos |
| 2 | Consultoría | Scope +regulatorio, 6→9m, honorarios +$1.5k, reportes quincenales, nueva cláusula PI |
| 3 | SaaS | Precio +$50/mes, disponibilidad 99.5→99.9%, soporte +sistema de tickets |
