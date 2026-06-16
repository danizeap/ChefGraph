# Brief

## Change

adopt-yeschef-ideas

## User Need

Tras revisar la versión paralela de Pablo (YesChef), queremos lo MEJOR de su backend sobre el nuestro:
enrutamiento más robusto y trazable, un RAG más rico, una lista de la compra con cantidades, y —lo más
valioso— que el agente RECUERDE al usuario entre sesiones.

## Problem

Nuestro backend ya es sólido, pero: (a) los routers llamaban al LLM incluso para transiciones obvias y
podían "retroceder" a pedir datos ya dados (clase de bug que sufrimos); (b) no había trazabilidad de por
qué se elegía cada ruta; (c) el RAG era keyword/fuzzy sin ranking ni fuentes; (d) no había lista de
ingredientes esperados con cantidades; (e) la memoria moría al cerrar el proceso.

## Scope

In scope (6 ideas adoptadas de YesChef):

1. Routing endurecido: escalera de overrides deterministas PRE-LLM (solo con LLM real) + guard anti-retroceso + `router_mode` (procedencia) en `runtime`.
2. `esperados`: ingredientes que la receta necesita con cantidad/esencial (en el prompt del plan, sin coste extra).
3. RAG estructurado: `retrieval_context` con scoring ponderado + `sources`, materializado una vez por turno.
4. Memoria persistida ENTRE sesiones (`memory_store.py`): perfil, cocina, sustituciones e incidentes; rehidrata como defaults (la sesión gana).
5. Tests de simulación de conversación de extremo a extremo (anti-stuck) + unit tests de overrides/RAG/memoria.
6. (Bug encontrado de paso) Arreglado el CUELGUE de la suite causado por el test de WebSocket: el servidor ahora envía bienvenida + pista de `demo` (el test ya esperaba ese segundo mensaje; el cambio está en `server.py`, NO en el test).

Out of scope:

- Separación planner/executor (`planned_action`) y migrar el estado a TypedDict: descartados; nuestro Pydantic+validadores es superior y la indirección no compensa a esta escala.
- Memoria persistida en el servidor web por `sid`: diferida (sí en CLI y en la UI visual).
- Enriquecer `data/*.json` con metadatos por registro (phase/dish_type): el RAG estructurado usa los campos que ya tenemos.

## Acceptance Criteria

- [x] Los routers resuelven transiciones obvias por estado sin LLM (con LLM real), no retroceden a datos ya dados, y cada ruta lleva `router_mode`.
- [x] El plan genera `ingredientes_esperados` (con cantidades) y ambas UIs los muestran.
- [x] `recuperar_estructurado` rankea por relevancia y reporta `sources`; se materializa en `state.retrieval_context` por turno y se ve en la UI (panel "Ruta & RAG").
- [x] La memoria persiste perfil/cocina/sustituciones/incidentes a JSON local, rehidrata como defaults, la sesión gana, y una carga corrupta no rompe.
- [x] Suite verde: **40 tests** en mock (28 previos + 12 nuevos).

## Impact Areas

- Backend: `routers.py`, `llm.py` (`ultimo_modo`), `knowledge.py`, `nodes.py` (ingesta/plan), `memory_store.py` (nuevo), `state.py` (campos), `graph.py` (snapshot).
- Frontend: `web/index.html` y `ui.py` (esperados con cantidades + panel "Ruta & RAG"; ui.py: indicador de memoria).
- Data model: nuevos campos `ingredientes.esperados`, `retrieval_context`, `persisted_memory`, `runtime.ruta_*`.
- API: el snapshot del WebSocket añade `ruta` y `retrieval` (aditivo).
- AI/model behavior: menos llamadas LLM (overrides); mismos prompts salvo el del plan (ahora pide `ingredientes_esperados`).
- Documentation: README, PARA_EL_PROFESOR.md.
- Operations/security: la memoria es local y `data/*.local.json` está en `.gitignore`; solo guarda preferencias de cocina, nunca secretos.

## Open Questions

- ¿Llevar la memoria persistida también al servidor web (por `sid`)? Diferido.
