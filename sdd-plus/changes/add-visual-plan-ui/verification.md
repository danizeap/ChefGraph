# Verification

## Change

add-visual-plan-ui

## Automated Checks

- [x] `python -m pytest -q` → 40 passed en mock (la UI no rompe la suite).
- [x] Smoke WebSocket (TestClient): cada mensaje incluye `estado`; `demo` rellena el plan (fase=cocina_activa, paso crítico).
- [x] Smoke Streamlit (AppTest): `ui.py` carga, procesa un turno y el botón demo funciona en mock.

## Manual Checks

- [x] La barra lateral del plan vivo (fase + qué hacer, usuario, pasos con criticidad, ingredientes) se actualiza por turno en ambas UIs.
- [x] El flujo de la entrega se conserva: `run_server` → http://127.0.0.1:8000 → `demo` → check-in por silencio.
- [x] Sin clave → modo demo (mock); con clave (barra lateral o `.env`) → LLM real.

## Documentation Updates

- [x] README, PARA_EL_PROFESOR.md y docs/PROMPT_PROFESOR.md actualizados (UI visual + barra lateral del plan vivo).
- [x] No se tocó el prompt entregado en el zip: sigue funcionando idéntico (la web :8000 solo se enriqueció).

## Result

Verde. Dos interfaces (WebSocket :8000 + Streamlit :8501) sobre un mismo motor; la suite pasa 40/40.
