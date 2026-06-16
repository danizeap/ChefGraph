# Tasks

## Change

adopt-yeschef-ideas

## Implementation

- [x] Cluster 1 — `routers.py`: escalera de overrides pre-LLM (gated a LLM real) + guard anti-retroceso + `router_mode`; `llm.py` `ultimo_modo`; `state.py` `runtime.ruta_*`; `graph.py` snapshot `ruta`. (llm-routing)
- [x] Cluster 2 — `esperados`: `state.py` campo + validador; `prompts.py` PLAN pide `ingredientes_esperados`; `llm.py` mock; `nodes.py` plan_provisional; `graph.py` snapshot; ambas UIs con cantidades. (state-model)
- [x] Cluster 3 — `knowledge.py` `recuperar_estructurado` (scoring + sources); `state.py` `retrieval_context`; `nodes.py` ingesta materializa por turno; `graph.py` snapshot `retrieval`; panel "Ruta & RAG" en ambas UIs. (knowledge-base-rag)
- [x] Cluster 4 — `memory_store.py` (cargar/aplicar/extraer/guardar); `state.py` `persisted_memory`; `app.py` `--memory-path`; `ui.py` "te recuerdo" + guardado por turno; `.gitignore` `data/*.local.json`. (persisted-memory)
- [x] Cluster 5 — `tests/test_yeschef_ideas.py`: unit de overrides/RAG/esperados/memoria + sims de conversación anti-stuck.
- [x] Bugfix — `server.py` envía bienvenida + pista de `demo` (arregla el CUELGUE de la suite: el test ya esperaba ese segundo mensaje; cambió `server.py`, no el test).
- [x] Verificación — 40 tests verde en mock; smokes de RAG, esperados, memoria (roundtrip + sesión-gana) y carga de la UI; subagente verifier.
