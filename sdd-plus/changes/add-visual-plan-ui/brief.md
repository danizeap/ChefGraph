# Brief

## Change

add-visual-plan-ui

## User Need

El profesor —y cualquiera que pruebe ChefGraph— quiere VER el plan vivo mientras conversa: en qué
fase está, qué pasos quedan y cuáles ya hizo, qué ingredientes le faltan y qué sustituciones hubo,
sin tener que leer el JSON. Es el corazón del proyecto (un plan que se actualiza contigo) hecho visible.

## Problem

La web en tiempo real (Nivel 3) solo mostraba el chat y un banner de 3 fases. El plan vivo —pasos,
criticidad, ingredientes, sustituciones— no era observable en ninguna interfaz. Nuestro compañero
Pablo construyó en paralelo una UI Streamlit muy visual del estado; queremos esa experiencia, pero
sobre nuestro backend endurecido (silencio en tiempo real, QA de cocina, delantal deliberado, Drydock).

## Scope

In scope:

- `ui.py`: nueva interfaz Streamlit que conversa con `ChefGraph` y pinta `snapshot_ui()` en la barra lateral.
- `web/index.html` + `server.py`: la web WebSocket (:8000) gana la misma barra lateral del plan vivo (payload aditivo).
- `chefgraph/graph.py`: `snapshot_ui()` — vista JSON-serializable del estado vivo, lectura atómica bajo lock.
- `chefgraph/llm.py`: `reiniciar_cliente()` — permite aplicar la clave/proveedor en caliente desde la UI.
- Lanzadores `run_ui.command` / `run_ui.bat`; `streamlit` en `requirements.txt`; docs (README, PARA_EL_PROFESOR, PROMPT_PROFESOR).

Out of scope:

- El flujo CONGELADO de la entrega: `run_server` → http://127.0.0.1:8000 → comando `demo` → check-in por silencio. Se conserva (el payload del WebSocket solo se AMPLÍA).
- Proveedor Groq: descartado (los modelos gratis pequeños son demasiado débiles para los contratos JSON de los routers/extractor).
- Memoria persistida y separación planner/executor de la versión de Pablo: diferidos para no desestabilizar el flujo endurecido.

## Acceptance Criteria

- [x] `streamlit run ui.py` arranca y la barra lateral muestra fase, usuario, plan (pasos con criticidad, paso actual, completados) e ingredientes (faltantes/sustituciones), actualizándose en cada turno.
- [x] La web :8000 muestra la misma barra lateral del plan vivo, y el flujo de la entrega (`demo` → cocina activa + check-in por silencio) sigue intacto.
- [x] Sin clave → modo demo (mock); con clave (barra lateral o `.env`) → LLM real.
- [x] La suite de pytest sigue verde y los smoke tests de ambas UIs pasan.

## Impact Areas

- Backend: `graph.py` (`snapshot_ui`), `server.py` (payload aditivo), `llm.py` (`reiniciar_cliente`).
- Frontend: `ui.py` (Streamlit), `web/index.html` (barra lateral del plan vivo).
- Data model: sin cambios (la UI solo LEE el estado).
- API: el mensaje del WebSocket añade el campo `estado` (compatible; `tipo`/`fase`/`texto` intactos).
- AI/model behavior: sin cambios (mismos prompts, routers y modelos).
- Documentation: README, PARA_EL_PROFESOR.md, docs/PROMPT_PROFESOR.md.
- Operations/security: sin cambios; la clave nunca se commitea (el hook de secretos sigue vigente); la UI la mantiene solo en memoria de sesión.

## Open Questions

- Ninguna pendiente. Groq, memoria persistida y planner/executor quedan explícitamente fuera de alcance.
