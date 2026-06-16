# Plan

## Change

add-visual-plan-ui

## Approach

Dar al plan vivo una cara visual sobre el MISMO motor `ChefGraph`, reutilizando un único snapshot:

1. `ChefGraph.snapshot_ui()` (graph): vista JSON-serializable del estado vivo, lectura atómica bajo lock.
2. `server.py`: helper `_msg(...)` que adjunta ese snapshot (`estado`) a CADA mensaje del WebSocket (aditivo; `tipo`/`fase`/`texto` intactos).
3. `web/index.html`: barra lateral del plan vivo (fase + "qué hacer ahora", usuario, pasos con criticidad/paso actual/completados, ingredientes con sustituciones), conservando chat + reconexión + check-ins.
4. `ui.py` (Streamlit, nuevo): la UI visual de Pablo portada a nuestro backend; clave/proveedor en la barra lateral (`reiniciar_cliente` en `llm.py`), botón demo, nueva sesión.
5. Lanzadores `run_ui.command`/`.bat`; `streamlit` en `requirements.txt`; docs.

## Files Expected To Change

- `chefgraph/graph.py` (`snapshot_ui`), `chefgraph/llm.py` (`reiniciar_cliente`), `server.py` (payload aditivo), `web/index.html` (barra lateral).
- `ui.py` (nuevo), `run_ui.command`/`run_ui.bat` (nuevos), `requirements.txt`, docs (README, PARA_EL_PROFESOR, PROMPT_PROFESOR).

## Risks

- Romper el flujo CONGELADO de la entrega (`run_server` → :8000 → `demo`): mitigado manteniendo `server.py`/`web` aditivos y el smoke de WebSocket.
- Streamlit no puede empujar el check-in por silencio: por eso la web :8000 sigue siendo la cara en tiempo real; Streamlit es la vista "dashboard".

## Rollback

Aditivo: borrar `ui.py` + lanzadores + la línea `streamlit` de `requirements.txt` y revertir la barra
lateral de `web/index.html` y el `estado` del payload. El motor y el resto de interfaces no se tocan.
