# Tasks

## Change

add-visual-plan-ui

## Implementation

- [x] Confirmar alcance y estándares — base = nuestro backend; UI de Pablo portada (no adoptada); flujo de la entrega congelado; sin Groq (ver decision-log).
- [x] `chefgraph/graph.py`: `snapshot_ui()` — vista JSON-serializable del estado vivo, lectura atómica bajo lock. (visual-plan-ui: Snapshot serializable)
- [x] `server.py`: payload aditivo `estado` en todos los envíos del WebSocket (welcome, reconexión, demo, turno, error, check-in). (visual-plan-ui: flujo intacto)
- [x] `web/index.html`: barra lateral del plan vivo (fase + qué hacer, usuario, plan con criticidad/paso actual/completados, ingredientes con sustituciones). (visual-plan-ui: render por turno)
- [x] `ui.py`: app Streamlit sobre `ChefGraph` que pinta el mismo `snapshot_ui()`; clave/proveedor en la barra lateral; botones demo y nueva sesión. (visual-plan-ui: render por turno)
- [x] `chefgraph/llm.py`: `reiniciar_cliente()` + cableado de la clave en caliente desde la barra lateral. (visual-plan-ui: clave en caliente)
- [x] `requirements.txt`: `streamlit`; lanzadores `run_ui.command` / `run_ui.bat`.
- [x] Docs: README, PARA_EL_PROFESOR.md, docs/PROMPT_PROFESOR.md.
- [x] Verificación: pytest (mock) verde + smoke tests de WebSocket y Streamlit (AppTest) + subagente verifier.
