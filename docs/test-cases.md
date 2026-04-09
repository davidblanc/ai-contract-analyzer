# Test Cases — Expected Outputs

Reference document mapping each image pair to its contract content and expected changes.
Use this to validate pipeline output correctness during testing and live demo.

---

## Pair 1 — Contrato de Licencia de Software

**Images:**
- Original: `data/test_contracts/documento_1__original.jpg`
- Amendment: `data/test_contracts/documento_1__enmienda.jpg`

**Parties:** TechNova S.A. (Licenciante) → DataBridge Soluciones S.R.L. (Licenciatario)
**Date:** 1 de marzo de 2024

**Expected changes:**

| Field | Original | Amendment |
|-------|----------|-----------|
| Plazo (Cláusula 2) | 12 meses | 24 meses |
| Pago anual (Cláusula 3) | USD 12.000 | USD 15.000 |
| Soporte (Cláusula 4) | Email | Email + chat |
| Terminación (Cláusula 5) | 30 días | 60 días |
| Nueva cláusula 7 | — | Protección de Datos |

**Test command:**
```bash
python -m src.main data/test_contracts/documento_1__original.jpg data/test_contracts/documento_1__enmienda.jpg
```

---

## Pair 2 — Contrato de Servicios de Consultoría

**Images:**
- Original: `data/test_contracts/documento_2__original.jpg`
- Amendment: `data/test_contracts/documento_2__enmienda.jpg`

**Parties:** Orion Consulting Group (Consultor) → GreenWave Energía S.A. (Cliente)
**Date:** 10 de enero de 2024

**Expected changes:**

| Field | Original | Amendment |
|-------|----------|-----------|
| Alcance (Cláusula 1) | Consultoría energía renovable | + análisis regulatorio |
| Duración (Cláusula 2) | 6 meses | 9 meses |
| Honorarios (Cláusula 3) | USD 8.000/mes | USD 9.500/mes |
| Entregables (Cláusula 4) | Reportes mensuales | Reportes quincenales |
| Nueva cláusula 7 | — | Propiedad Intelectual |

**Test command:**
```bash
python -m src.main data/test_contracts/documento_2__original.jpg data/test_contracts/documento_2__enmienda.jpg
```

---

## Pair 3 — Contrato de Servicio SaaS

**Images:**
- Original: `data/test_contracts/documento_3__original.jpg`
- Amendment: `data/test_contracts/documento_3__enmienda.jpg`

**Parties:** CloudMetrics Ltd. (Proveedor) → RetailPulse S.A. (Cliente)
**Date:** 1 de febrero de 2024

**Expected changes:**

| Field | Original | Amendment |
|-------|----------|-----------|
| Precio (Cláusula 3) | USD 1.200/mes | USD 1.250/mes |
| Disponibilidad (Cláusula 4) | 99,5% | 99,9% |
| Soporte (Cláusula 5) | Email | Email + sistema de tickets |

**Test command:**
```bash
python -m src.main data/test_contracts/documento_3__original.jpg data/test_contracts/documento_3__enmienda.jpg
```

---

## Validation Checklist

When running the pipeline, verify that:
- [ ] `sections_changed` includes the correct section identifiers (e.g. "2. Plazo", "3. Pago")
- [ ] `topics_touched` covers the right legal categories
- [ ] `summary_of_the_change` mentions the specific numeric values (amounts, dates, percentages)
- [ ] No expected change is omitted from the summary
- [ ] Langfuse dashboard shows `contract-analysis` trace with 4 child spans
