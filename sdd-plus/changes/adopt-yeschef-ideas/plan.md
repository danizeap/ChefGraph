# Plan

## Change

adopt-yeschef-ideas

## Approach

Implementación por clusters, con la suite de tests verde después de cada uno (para aislar regresiones):

1. Routing endurecido: `runtime.ruta_*` (state), `ultimo_modo` (llm), escalera de overrides pre-LLM gated a LLM real + guard anti-retroceso + `router_mode` (routers), `ruta` en el snapshot (graph).
2. `esperados`: campo + validador (state), el prompt del plan los pide (prompts), mock (llm), almacenado en `plan_provisional` (nodes), snapshot (graph), mostrado con cantidades en ambas UIs.
3. RAG estructurado: `recuperar_estructurado` con scoring + fuentes (knowledge), `retrieval_context` (state), materializado por turno en `ingesta` (nodes), `retrieval` en snapshot (graph), panel "Ruta & RAG" en ambas UIs.
4. Memoria persistida: `memory_store.py` (cargar/aplicar/extraer/guardar), `persisted_memory` (state), `--memory-path` (app), indicador + guardado por turno (ui), `.gitignore`.
5. Tests: `tests/test_yeschef_ideas.py` (unit de overrides/RAG/esperados/memoria + sims anti-stuck).

## Files Expected To Change

- `chefgraph/`: `routers.py`, `llm.py`, `knowledge.py`, `nodes.py`, `state.py`, `graph.py`, **`memory_store.py` (nuevo)**.
- `web/index.html`, `ui.py`, `app.py`, `server.py` (fix del test colgado), `.gitignore`, `prompts.py`.
- `tests/test_yeschef_ideas.py` (nuevo); docs (README, PARA_EL_PROFESOR).

## Risks

- Tocar los routers (núcleo endurecido): mitigado gateando los overrides a LLM real y con tests unitarios de la función pura `_override_pre` + suite completa tras cada cluster.
- Memoria pisando la sesión: mitigado con la regla "la sesión gana" (defaults) y un test que lo comprueba.
- Escritura de ficheros de memoria: local y en `.gitignore`; tolerante a corrupción.

## Rollback

Cada cluster es aditivo y aislado. Revertir = quitar `memory_store.py`, los campos nuevos del estado y
las guardas de `routers.py` (volver al mapeo directo LLM→nodo). Las UIs degradan solas si el snapshot no
trae `ruta`/`retrieval`/`esperados`.
