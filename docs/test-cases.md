# Casos de Prueba — Outputs Esperados

Documento de referencia que mapea cada par de imágenes con el contenido del contrato y los cambios esperados.
Usar para validar la correctitud del output del pipeline durante las pruebas y la demo en vivo.

---

## Par 1 — Contrato de Licencia de Software

**Imágenes:**
- Original: `data/test_contracts/documento_1__original.jpg`
- Enmienda: `data/test_contracts/documento_1__enmienda.jpg`

**Partes:** TechNova S.A. (Licenciante) → DataBridge Soluciones S.R.L. (Licenciatario)
**Fecha:** 1 de marzo de 2024

**Cambios esperados:**

| Campo | Original | Enmienda |
|-------|----------|----------|
| Plazo (Cláusula 2) | 12 meses | 24 meses |
| Pago anual (Cláusula 3) | USD 12.000 | USD 15.000 |
| Soporte (Cláusula 4) | Correo electrónico | Correo + chat |
| Terminación (Cláusula 5) | 30 días | 60 días |
| Nueva cláusula 7 | — | Protección de Datos |

**Comando de prueba:**
```bash
python -m src.main data/test_contracts/documento_1__original.jpg data/test_contracts/documento_1__enmienda.jpg
```

---

## Par 2 — Contrato de Servicios de Consultoría

**Imágenes:**
- Original: `data/test_contracts/documento_2__original.jpg`
- Enmienda: `data/test_contracts/documento_2__enmienda.jpg`

**Partes:** Orion Consulting Group (Consultor) → GreenWave Energía S.A. (Cliente)
**Fecha:** 10 de enero de 2024

**Cambios esperados:**

| Campo | Original | Enmienda |
|-------|----------|----------|
| Alcance (Cláusula 1) | Consultoría energía renovable | + análisis regulatorio |
| Duración (Cláusula 2) | 6 meses | 9 meses |
| Honorarios (Cláusula 3) | USD 8.000/mes | USD 9.500/mes |
| Entregables (Cláusula 4) | Reportes mensuales | Reportes quincenales |
| Nueva cláusula 7 | — | Propiedad Intelectual |

**Comando de prueba:**
```bash
python -m src.main data/test_contracts/documento_2__original.jpg data/test_contracts/documento_2__enmienda.jpg
```

---

## Par 3 — Contrato de Servicio SaaS

**Imágenes:**
- Original: `data/test_contracts/documento_3__original.jpg`
- Enmienda: `data/test_contracts/documento_3__enmienda.jpg`

**Partes:** CloudMetrics Ltd. (Proveedor) → RetailPulse S.A. (Cliente)
**Fecha:** 1 de febrero de 2024

**Cambios esperados:**

| Campo | Original | Enmienda |
|-------|----------|----------|
| Precio (Cláusula 3) | USD 1.200/mes | USD 1.250/mes |
| Disponibilidad (Cláusula 4) | 99,5% | 99,9% |
| Soporte (Cláusula 5) | Correo electrónico | Correo + sistema de tickets |

**Comando de prueba:**
```bash
python -m src.main data/test_contracts/documento_3__original.jpg data/test_contracts/documento_3__enmienda.jpg
```

---

## Lista de Verificación

Al ejecutar el pipeline, verificar que:
- [ ] `sections_changed` incluye los identificadores correctos de sección (ej. "2. Plazo", "3. Pago")
- [ ] `topics_touched` cubre las categorías legales correctas
- [ ] `summary_of_the_change` menciona los valores numéricos específicos (montos, fechas, porcentajes)
- [ ] Ningún cambio esperado está omitido del resumen
- [ ] El dashboard de Langfuse muestra la traza `contract-analysis` con 4 spans hijo
