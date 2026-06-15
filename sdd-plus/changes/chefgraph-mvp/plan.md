# Plan: chefgraph-mvp

## Estructura de módulos (relaciona specs → código)

| Módulo | Responsable | Capacidad |
| --- | --- | --- |
| `chefgraph/state.py` | Modelos Pydantic para el estado vivo + modelo de paso; init + validación | state-model |
| `chefgraph/llm.py` | LLM agnóstico de proveedor (openai/anthropic/mock), selección de modelo, fallback sin clave | state-model (runtime) |
| `chefgraph/knowledge.py` | Carga `data/*.json`; utilidades de recuperación por palabra clave/difusa; inyecta hechos en los prompts | knowledge-base-rag |
| `chefgraph/utils.py` | `_parsear_json()` (json-repair + validación), pequeñas utilidades | (robustez transversal) |
| `chefgraph/prompts.py` | Prompts de sistema: extractor, viabilidad, plan, conversacional, routers | (transversal) |
| `chefgraph/memory.py` | Invariante de versionado, append de `change_log`/`cooking_log`, snapshot | state-model (SoT) |
| `chefgraph/routers.py` | Routers LLM de pre-cocina + cocina-activa; fallback seguro | llm-routing |
| `chefgraph/nodes.py` | Funciones de nodo para todas las fases | pre-cocina-planning, viability-evaluation, market-loop, handoff-delantal, active-cooking |
| `chefgraph/graph.py` | Ensambla LangGraph: ≥4 nodos, aristas condicionales, entrada, END | graph-structure |
| `app.py` | Demo CLI: interactiva + `--scenario caso1..5` | (punto de entrada) |
| `data/*.json` | techniques, substitutions, equipment_rules | knowledge-base-rag |
| `tests/` | tests de estado, enrutamiento y escenarios | (verificación) |
| `examples/` | conversación(es) de prueba completa(s) grabada(s) | (verificación) |
| `demo.ipynb` | notebook que ejecuta la demo guionizada con JSON/logs visibles | (entregable) |

## Orden de construcción (ejecutar de extremo a extremo lo antes posible)

1. Base de conocimiento `data/*.json`.
2. `state.py` — estado vivo tipado + modelo de paso + init/validate.
3. `llm.py` — cliente agnóstico de proveedor incl. backend `mock` determinista.
4. `knowledge.py` — recuperación sobre la KB JSON.
5. `utils.py` + `prompts.py` — parseo de JSON + prompts de sistema.
6. `memory.py` — versionado + invariantes de log (única fuente de verdad).
7. `nodes.py` — pre-cocina → plan → viabilidad → mercado → handoff → cocina activa.
8. `routers.py` — los dos routers LLM con fallbacks.
9. `graph.py` — ensamblar + compilar el LangGraph.
10. `app.py` — CLI + ejecutor de escenarios guionizados; conseguir que el Caso 1 funcione de extremo a extremo.
11. `tests/` + grabar `examples/conversation_full_market.md` con la clave real de OpenAI.
12. `demo.ipynb`, integrar Drydock en vivo, ejecutar `verify` + el subagente `verifier`.

## Notas de enfoque

- Chat + extracción en dos pasos por turno (separar la respuesta conversacional de la extracción JSON).
- Todo cambio de plan pasa por `memory.py` para que no se pueda eludir el invariante de versionado.
- Los routers devuelven JSON estricto; `_parsear_json()` + un nodo por defecto seguro los hacen robustos.
- El backend `mock` devuelve respuestas guionizadas pero realistas para que el grafo + la demo se ejecuten sin clave.
