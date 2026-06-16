# Verification

## Change

adopt-yeschef-ideas

## Automated Checks

- [x] `python -m pytest -q` → **40 passed** (28 previos + 12 nuevos), en mock, sin clave.
- [x] RAG estructurado: "sellar carne" rankea top con score y `sources=[techniques.json, equipment_rules.json]`.
- [x] `esperados` se pueblan desde el plan (mock JSON válido).
- [x] Memoria: roundtrip persiste perfil/cocina/sustituciones/incidentes; la sesión gana sobre la memoria; carga corrupta no rompe.
- [x] UI Streamlit (`ui.py`) carga y procesa un turno con memoria + esperados + debug (Streamlit AppTest).

## Manual Checks

- [x] Routers: overrides deterministas verificados por unit test (mercado, planificación, viabilidad, plan); bail ante consulta/listo; error en cocina → rescate.
- [x] Procedencia `router_mode` se registra en `runtime` y se muestra en el panel "Ruta & RAG" de ambas UIs.

## Documentation Updates

- [x] README + PARA_EL_PROFESOR actualizados (conteo de tests, memoria y novedades).
- [ ] Specs vivas: sincronizar deltas (llm-routing, knowledge-base-rag, persisted-memory) con `/drydock:sync` al archivar.

## Result

Verde. 40/40 tests en mock. Pendiente al archivar: subagente verifier (independiente) y sync de specs.
