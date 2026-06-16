# Decision Log

## Change

adopt-yeschef-ideas

## Decisions

| Date | Decision | Reason | Alternatives Considered |
| --- | --- | --- | --- |
| 2026-06-16 | Overrides pre-LLM SOLO con LLM real (gated a `provider != mock`) | En mock el estado no se rellena (el extractor devuelve `{}`); cortocircuitar haría bucles y rompería el demo sin clave y los tests | Aplicar siempre; no aplicar nunca |
| 2026-06-16 | NO portar el handoff por keyword; el override hace bail ante "listo" | Ya tenemos el clasificador LLM de "listo AHORA vs luego"; un keyword reintroduciría el bug de saltar a cocinar desde el súper | Override de handoff por keyword (como YesChef) |
| 2026-06-16 | RAG estructurado pragmático sobre los campos que ya tenemos | Nuestro `data/*.json` no trae los metadatos de filtro de YesChef (phase/dish_type/skill_level); enriquecer 3 ficheros era alto coste por poco valor | Enriquecer los JSON con metadatos por registro |
| 2026-06-16 | Memoria como defaults (la sesión gana); upsert idempotente | Evita que un recuerdo viejo contamine una intención nueva y que el JSON crezca sin control | Memoria como override; volcado completo del estado |
| 2026-06-16 | Descartar planner/executor y TypedDict de YesChef | La indirección de `planned_action` no compensa a esta escala (`router_mode` da el 80%); nuestro Pydantic+validadores es más robusto que su TypedDict | Adoptar planner/executor; migrar a TypedDict |
| 2026-06-16 | Arreglar el test de WebSocket colgado enviando bienvenida + pista de `demo` | El test esperaba 2 mensajes al conectar y el server enviaba 1 → colgaba TODA la suite; la pista además mejora la UX del demo | Borrar el assert del test |
