# ChefGraph — Revisión de especificación (crítica adversarial)

**Todos los requisitos cubiertos (borrador original):** False → **tras las correcciones siguientes: cubierto.**

> **Disposición (v1, aplicada 2026-06-14):**
> - 🔴 T3 graph-structure → **CORREGIDO** (nueva capacidad `graph-structure`).
> - 🟠 F4 producción de estado de usuario → **CORREGIDO** (`active-cooking` Capture User Cooking State + campos de `state-model`).
> - 🟠 F9 estilo de servicio → **CORREGIDO** (`pre-cocina-planning` Capture Service Style).
> - 🟠 fuente única de verdad / drift → **CORREGIDO** (`state-model` SoT + Silence Window Derivation).
> - 🟠 gate de handoff determinista-vs-LLM → **CORREGIDO** (aclarado en `state-model` Handoff Readiness Gating State).
> - 🟡 confirmados_finales ruta sin mercado → **CORREGIDO** (`pre-cocina-planning` Finalize Confirmed Ingredients).
> - 🟡 alineación de campos de paso, enum `viabilidad.decision` → **APLAZADO a implementación** (riesgo bajo; aplicado en código + pruebas).
>
> Hallazgos originales completos a continuación.

**Notas de cobertura:** Se trazaron todos los T1-T4 y F1-F10 frente a las ocho especificaciones y el documento maestro (C:\\Users\\Daniel Paez\\Desktop\\Chefgraph\\docs\\CHEFGRAPH_MASTER_DOC.md).

BIEN CUBIERTO:
- T1 (RAG): knowledge-base-rag es responsable por completo de tres fuentes JSON locales con carga, recuperación difusa/por palabras clave, gestión de ausencia de coincidencias e inyección en los prompts de viabilidad/mercado/planificación/cocina activa. Reforzado en viability-evaluation (equipment_rules) y market-loop (substitutions). Sólido, concreto y con robustez.
- T2 (enrutamiento LLM): llm-routing define dos enrutadores genuinamente inferidos por LLM. El escenario 'Different messages can yield different routes from the same state' es precisamente la evidencia que distingue la inferencia de un if booleano. El enrutador cocina-activa también enruta según criticidad+log, no según un booleano. Estos dos enrutadores NO son booleanos disfrazados. El ÚNICO punto débil es el gate de handoff (véanse inconsistencias): mezcla un gate booleano determinista con una clasificación LLM de 'es esto una señal de disposición' y debería separarse.
- T4 (memoria): state-model 'Three-Layer Conversational Memory' + 'decisions survive beyond the message window'; reflejado en pre-cocina, market-loop, active-cooking. Sólido.
- F1 tiempo, F2 presupuesto, F3 restricciones, F5 paralelización, F6 puntos de no retorno, F7 gestión de errores, F8 confirmaciones obligatorias, F10 snapshot tienen cada uno un requisito+escenario concreto (modelo de pasos de state-model + pre-cocina + viability + active-cooking + handoff).
- Robustez: las OCHO especificaciones contienen al menos un escenario de fallo (objeto de estado inválido, JSON de extractor/enrutador/snapshot malformado, veredicto fuera de dominio, id de paso ausente, ventana de silencio ausente, fuente de KB ausente/malformada). Esta dimensión es sólida.

DEBILIDADES PRINCIPALES (detalle en gaps/inconsistencias/punch_list):
- T3 está huérfano: ningún requisito afirma que el grafo se construye con >=4 nodos y >=1 arista condicional. Esta es la corrección más importante: es un criterio de aceptación duro actualmente no verificable.
- F4 está cubierto a medias: se consume pero nunca se produce. usuario.estado_actual.* nunca se escribe en el estado por ningún requisito.
- F9 es solo una etiqueta: trazado a servicio.ocasion sin un campo ni escenario de estilo de servicio concreto.
- Varios campos de estado declarados están huérfanos (usuario.detalle_explicacion, handoff.condiciones_cumplidas) y varios campos referenciados no están declarados (datos_pendientes), de modo que la forma canónica de state-model y las especificaciones que la usan no están del todo reconciliadas.
- La duplicación entre especificaciones de la semántica de versionado/change_log/reevaluación/modelo-de-pasos con listas de campos y disparadores sutilmente distintas crea un riesgo real de drift en el momento de la implementación; designar state-model como fuente única de verdad y referenciarla.

## Gaps

- T3 (grafo LangGraph con >=4 nodos y >=1 arista condicional) NO tiene un requisito+escenario responsable. llm-routing etiqueta 'T3' en los requisitos de vocabulario de enrutador, pero nunca afirma que el grafo se construye con >=4 nodos y >=1 arista condicional, y ningún escenario verifica la estructura. Un implementador podría superar todos los escenarios sin construir un grafo conforme.
- Falta el lado de producción de F4: ninguna especificación captura/extrae usuario.estado_actual.estres, .manos_ocupadas o .prefiere_respuestas_cortas al estado. active-cooking solo los CONSUME. state-model nunca enumera usuario.estado_actual ni sus subcampos como campos rastreados con un escenario.
- F9 (estilo de servicio) solo está débilmente implícito vía servicio.ocasion. Ningún campo ni requisito define concretamente 'estilo de servicio' como algo distinto de 'ocasión', y ningún escenario lo ejercita.
- usuario.detalle_explicacion (presente en la sección 5 del documento maestro, estado vivo) nunca se rastrea, establece ni referencia por ningún requisito, de modo que un campo de estado declarado queda huérfano.
- datos_pendientes (referenciado por el prompt extractor de la sección 9 del documento maestro y la especificación pre-cocina 'pending data') nunca se define en la forma canónica de state-model: las especificaciones lo referencian sin que exista en el esquema.
- handoff.condiciones_cumplidas (sección 12 del documento maestro) nunca se modela: las especificaciones rastrean solo bloqueantes (el lado negativo), dejando el contrato bilateral de handoff especificado a medias.
- Ningún requisito es responsable de calcular ingredientes.confirmados_finales para la ruta sin mercado (el usuario tiene todo en casa -> NODO 13); solo market-loop lo escribe, y sin embargo handoff hace gate sobre él.

## Inconsistencias

- El gate de disposición se describe TANTO como 'the single boolean gate' (state-model, handoff-delantal) COMO como 'routing SHALL be decided by an LLM rather than a classic boolean if'. El gate en sí (bloqueantes vacío Y disposición explícita) es determinista; solo la interpretación de la SEÑAL de disposición se infiere por LLM. La especificación confunde un gate determinista con el enrutamiento LLM.
- La regla de invalidación de plan está duplicada y puede derivar: state-model 'Plan-Change Versioning Invariant' se solapa con handoff-delantal 'Plan Invalidation Resets Readiness' con listas de disparadores distintas (state-model: plato/personas/equipamiento/ingredientes/viabilidad/estructura-de-pasos; handoff: sustitución de mercado/cambio de viabilidad/reversión de plan). No se designa ninguna fuente única de verdad.
- La forma de la entrada de change_log (version, fase, cambio, motivo, impacto) y la semántica de reevaluación se redefinen en 4 lugares (state-model, viability-evaluation, market-loop, active-cooking) en vez de definirse una vez y referenciarse.
- La lista de campos del modelo de pasos diverge: state-model 'Cooking-Step Model Integrity' enumera 16 campos incluyendo requiere_intervencion_activa/tiempo_estimado_min/complejidad/atencion; el escenario 'Produce the Provisional Plan' de pre-cocina omite varios, de modo que los pasos provisionales pueden generarse sin campos canónicos.
- silencio_permitido_segundos y paso.check_in_segundos se usan indistintamente (la ventana de silencio se 'deriva de' el check-in) pero la regla de derivación nunca se enuncia como un único requisito autoritativo, de modo que dos campos para el mismo concepto pueden divergir.
- viabilidad.decision se referencia pero nunca se le asigna un conjunto enumerado de valores, a diferencia de viabilidad.estado que está estrictamente restringido a viable/adaptable/no_viable: un rigor inconsistente que produce decisiones de texto libre.
- handoff.condiciones_cumplidas (lado positivo, documento maestro 12) se descarta silenciosamente mientras que bloqueantes (lado negativo) sí se modela, de modo que el contrato JSON de handoff solo está representado a medias.

## Punch list

- **[critical]** T3 (>=4 nodos LangGraph + >=1 arista condicional) no tiene un requisito+escenario responsable en ninguna especificación. Es un criterio de aceptación duro que un implementador podría violar superando todos los escenarios existentes.
  - Fix: Añadir un requisito concreto (en llm-routing o una nueva capacidad graph-structure) de que el sistema DEBE construir un LangGraph con al menos 4 nodos reales y al menos 1 arista condicional, con un escenario que nombre las aristas condicionales (la arista del enrutador pre-cocina y la arista del enrutador cocina-activa) y afirme el recuento de nodos. Sin esto, T3 es no verificable.
- **[high]** F4 (estado del usuario durante la cocción) no tiene lado de producción. usuario.estado_actual.estres / manos_ocupadas / prefiere_respuestas_cortas se leen en active-cooking pero ningún requisito los captura/escribe, y no se enumeran como campos rastreados en state-model.
  - Fix: Añadir un requisito + escenario de active-cooking (o state-model) que extraiga/establezca usuario.estado_actual.* a partir de la conversación durante la cocción (p. ej. 'tengo las manos llenas' -> manos_ocupadas=true), y enumerar usuario.estado_actual y sus tres subcampos explícitamente en la Canonical Living State Shape de state-model con un escenario de inicialización.
- **[high]** F9 (estilo de servicio) solo está vagamente mapeado a servicio.ocasion. Ningún requisito define el estilo de servicio como un concepto distinto y ningún escenario lo ejercita.
  - Fix: O bien añadir un campo servicio explícito para el estilo de servicio con un escenario Gather-Service-Context que lo capture, o añadir un requisito explícito que indique que F9 se modela deliberadamente como servicio.ocasion + servicio.preferencias. No dejar F9 satisfecho por mera asociación de etiqueta.
- **[high]** La semántica de invalidación de plan / change_log / reevaluación se redefine en 3-4 especificaciones con listas de disparadores y campos divergentes, lo que invita al drift.
  - Fix: Designar state-model como la fuente única de verdad para el invariante de versionado, la forma de la entrada de change_log y la lista de disparadores de invalidación de disposición. Hacer que viability-evaluation, market-loop, handoff-delantal y active-cooking la referencien en vez de reformularla con listas de disparadores distintas.
- **[high]** El gate de disposición de handoff se describe simultáneamente como 'a single boolean gate' y como 'routed by an LLM, not a boolean if', una contradicción que enturbia si T2 queda genuinamente satisfecho en el handoff.
  - Fix: Dividir en dos requisitos: (1) un gate determinista (ready_to_cook = bloqueantes vacío Y disposición explícita confirmada) y (2) una clasificación LLM de si el último mensaje ES una señal de disposición frente a algo fuera de tema/pre-cocina. El LLM decide 'es esto una señal de disposición', NO 'está abierto el gate'.
- **[medium]** La lista de campos del modelo de pasos diverge entre state-model (16 campos incluyendo requiere_intervencion_activa, tiempo_estimado_min, complejidad, atencion) y el escenario de plan provisional de pre-cocina (omite varios).
  - Fix: Hacer que 'Produce the Provisional Plan' de pre-cocina referencie textualmente la lista canónica de campos de paso de state-model, o alinear su escenario con los 16 campos, de modo que los pasos generados no puedan carecer de campos que el modelo canónico obliga.
- **[medium]** datos_pendientes y handoff.condiciones_cumplidas se referencian en especificaciones/prompts pero están ausentes de la forma canónica de estado; usuario.detalle_explicacion está en la forma canónica pero ningún requisito lo referencia.
  - Fix: Reconciliar el esquema: añadir datos_pendientes y handoff.condiciones_cumplidas a la Canonical Living State Shape de state-model (dar a condiciones_cumplidas un requisito de mantenimiento paralelo a bloqueantes), o eliminar las referencias colgantes. O bien descartar usuario.detalle_explicacion o darle un requisito responsable.
- **[medium]** ingredientes.confirmados_finales no tiene responsable para la ruta sin mercado. pre-cocina puebla en_casa/faltantes; solo market-loop escribe confirmados_finales, y sin embargo handoff hace gate sobre él.
  - Fix: Añadir un requisito (pre-cocina o state-model) que calcule ingredientes.confirmados_finales a partir de en_casa (+ comprado/sustituciones cuando hubo viaje al mercado) antes de la lista de verificación de handoff, con un escenario para la ruta 'tiene todo en casa' de modo que el gate sea satisfacible sin un viaje al mercado.
- **[low]** viabilidad.decision carece de un conjunto enumerado de valores mientras que viabilidad.estado está estrictamente restringido, una inconsistencia de rigor que produce valores de decisión de texto libre.
  - Fix: Restringir viabilidad.decision a un vocabulario explícito (p. ej. proceder, adaptar, cambiar_plato, recolectar_datos) en viability-evaluation, reflejando estado, y rechazar valores de decisión fuera de vocabulario.
- **[low]** La derivación de silencio_permitido_segundos vs check_in_segundos está implícita pero nunca se enuncia como una única regla autoritativa, de modo que los dos campos que rastrean el mismo concepto de silencio pueden divergir.
  - Fix: Añadir un requisito explícito (state-model o knowledge-base-rag) que indique que estado_cocina.silencio_permitido_segundos se deriva del paso.check_in_segundos del paso activo (con el fallback de valor por defecto seguro existente), de modo que la relación tenga una fuente única.
