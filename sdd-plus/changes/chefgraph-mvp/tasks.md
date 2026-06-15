# Tareas: chefgraph-mvp

## Base
- [x] `data/techniques.json`, `data/substitutions.json`, `data/equipment_rules.json` (datos iniciales del documento maestro §7)
- [x] `chefgraph/state.py` — estado vivo con Pydantic + modelo de paso, inicialización + validación (spec state-model)
- [x] `chefgraph/llm.py` — cliente agnóstico al proveedor (openai/anthropic/mock) + selección de modelo + alternativa sin clave
- [x] `chefgraph/utils.py` — `_parsear_json()` (json-repair + validación) y utilidades
- [x] `chefgraph/knowledge.py` — carga + recuperación por palabra clave/fuzzy sobre `data/*.json` (spec knowledge-base-rag)

## Lógica principal
- [x] `chefgraph/prompts.py` — prompts de extractor, viabilidad, plan, conversacional, router (documento maestro §9)
- [x] `chefgraph/memory.py` — invariante de versionado + change_log/cooking_log + snapshot (state-model SoT)
- [x] `chefgraph/nodes.py` — nodos de planificación de pre-cocina (intención, servicio, perfil, inventario, ingredientes, JSON, plan)
- [x] `chefgraph/nodes.py` — evaluación de viabilidad + adaptación (alternativas no complacientes)
- [x] `chefgraph/nodes.py` — bucle de mercado (lista inteligente, conversación dinámica, actualización del plan + sustituciones)
- [x] `chefgraph/nodes.py` — handoff (checklist de confirmación, snapshot, entrada controlada)
- [x] `chefgraph/nodes.py` — cocina activa (cambio de modelo, guía de pasos, registro, rescates, silencio, PoNR, confirmaciones, cierre)
- [x] `chefgraph/routers.py` — routers LLM de pre-cocina + cocina-activa + alternativa segura (spec llm-routing)
- [x] `chefgraph/graph.py` — ensamblar LangGraph: ≥4 nodos, aristas condicionales, entrada, END (spec graph-structure)

## Demo + prueba
- [x] `app.py` — demo de CLI (interactiva + `--scenario caso1`)
- [x] Conseguir que el **Caso 1** funcione de extremo a extremo (intención → mercado → reevaluación → delantal → activa → cierre)
- [x] `tests/test_state.py`, `tests/test_routes.py`, `tests/test_scenarios.py`
- [x] Grabar `examples/conversation_full_market.md` con la clave real de OpenAI
- [x] Casos 2–5 (no viable, escala, error a mitad de cocción, silencio) ejecutados en vivo → `examples/`
- [x] `demo.ipynb` — notebook que ejecuta la demo guionizada con el JSON vivo / change_log / cooking_log visibles

## Exhibición + cierre
- [x] Incorporar Drydock en vivo dentro del repositorio (skills/comandos/agentes de `.claude/` + hooks)
- [x] `python scripts/sdd.py verify chefgraph-mvp` pasa correctamente
- [x] El subagente `verifier` revisa el diff + tests + evidencia (PASS WITH OPEN QUESTIONS → hallazgos corregidos)
- [x] Pulido de README/DRYDOCK + commit final

## Mejoras post-MVP
- [x] Capacidad "GPT para cocina": consulta libre / investigacion / sugerencias (`consulta_general`, spec `cooking-qa`)
- [x] Silencio wall-clock en 3 niveles (spec `wall-clock-silence`): input-timeout (CLI), reloj de fondo (`clock.py`), servidor web async (`server.py` + `web/`)
