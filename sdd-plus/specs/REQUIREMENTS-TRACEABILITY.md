# ChefGraph — Trazabilidad de Requisitos

Asigna los requisitos técnicos obligatorios del enunciado (T1-T4) y los
diez requisitos funcionales fijos del documento maestro (F1-F10) a la(s)
especificación(es) de capacidad que los cubre(n).

## Trazabilidad

| Requisito | Cubierto por |
| --- | --- |
| T1 — RAG sobre al menos una fuente externa | knowledge-base-rag :: recuperación sobre la base de conocimiento JSON local (data/techniques.json, data/substitutions.json, data/equipment_rules.json) mediante helpers de recuperación |
| T2 — Enrutamiento inferido por LLM en >=1 punto | llm-routing :: requisitos de Router pre-cocina y Router cocina activa (el siguiente nodo lo decide un LLM que analiza el mensaje + el estado, emitiendo JSON next_node/reason/updates) |
| T3 — Grafo LangGraph con >=4 nodos y >=1 arista condicional | **graph-structure** :: Topología Mínima del Grafo (>=4 nodos, >=1 arista condicional, recuentos verificables) + Aristas Condicionales Enrutadas por LLM (aristas de router pre-cocina y cocina-activa) |
| T4 — Memoria conversacional | state-model :: requisito de Memoria Conversacional en Tres Capas (messages + plan_actual + change_log/cooking_log) e Invariante de Versionado de Cambios de Plan |
| F1 — Tiempo disponible | state-model :: Forma Canónica del Estado Vivo (servicio.tiempo_disponible_min); evaluado por viability-evaluation |
| F2 — Presupuesto | state-model :: Forma Canónica del Estado Vivo (servicio.presupuesto, mercado.presupuesto_afectado); aplicado en market-loop y viability-evaluation |
| F3 — Restricciones y preferencias dietéticas | state-model :: Forma Canónica del Estado Vivo (servicio.restricciones, servicio.preferencias); capturadas en pre-cocina-planning, verificadas en viability-evaluation |
| F4 — Estado del usuario mientras cocina | **active-cooking** :: Capturar el Estado de Cocina del Usuario (produce usuario.estado_actual.*) + Guía Paso a Paso (lo consume); state-model enumera los campos + Derivación de la Ventana de Silencio |
| F5 — Paralelización según la capacidad | state-model :: Integridad del Modelo de Paso de Cocina (paso.puede_hacerse_en_paralelo frente a cocina_disponible.capacidades); planificado en pre-cocina-planning, ejecutado en active-cooking |
| F6 — Puntos de no retorno | state-model :: Integridad del Modelo de Paso de Cocina (paso.punto_no_retorno) e Invariante de Versionado de Cambios de Plan; aplicado por active-cooking (nodos punto_no_retorno / confirmacion_critica) |
| F7 — Gestión de errores durante la cocción | state-model :: Memoria Conversacional en Tres Capas + Invariante de Versionado de Cambios de Plan (incidentes en cooking_log, reversionado del plan); impulsado por active-cooking (rescate_culinario) y llm-routing (router de active-cooking) |
| F8 — Confirmaciones obligatorias en pasos críticos | state-model :: Integridad del Modelo de Paso de Cocina (paso.requiere_confirmacion_usuario, paso.criticidad); aplicado por active-cooking (confirmacion_critica) |
| F9 — Estilo de servicio | **pre-cocina-planning** :: Capturar el Estilo de Servicio (servicio.ocasion + servicio.preferencias condicionan la complejidad / presentación del plan) |
| F10 — Instantánea antes del delantal | state-model :: Estado de Control de Preparación para el Handoff (handoff.snapshot_delantal); producido por handoff-delantal |

## Reconciliación Posterior a la Revisión (correcciones aplicadas 2026-06-14)

- **T3** → la nueva capacidad `graph-structure` es responsable de la garantía de >=4 nodos / >=1 arista condicional.
- **F4** lado productor → `active-cooking` "Capturar el Estado de Cocina del Usuario"; campos enumerados en `state-model`.
- **F9** → `pre-cocina-planning` "Capturar el Estilo de Servicio".
- **Deriva / única fuente de verdad** → `state-model` "Única Fuente de Verdad para la Semántica del Plan y la Memoria" + "Derivación de la Ventana de Silencio".
- **Ruta de confirmados_finales sin mercado** → `pre-cocina-planning` "Finalizar Ingredientes Confirmados".

## Glosario del Estado Canónico

| Campo | Significado |
| --- | --- |
| `fase_actual` | Cadena de nivel superior que marca la macro-fase actual de la sesión: uno de pre_cocina, mercado, cierre_pre_cocina o cocina_activa. |
| `runtime.modelo_actual` | Selector conceptual del modelo en uso actualmente: small_fast durante la pre-cocción, strong_realtime durante la cocción activa. |
| `runtime.modo_operacion` | Modo de operación del runtime: pre_cocina o cocina_activa; cambia solo cuando handoff.ready_to_cook es true. |
| `usuario.nivel_cocina` | Nivel de habilidad culinaria autodeclarado por el usuario (p. ej. principiante, intermedio, avanzado); condiciona la profundidad de las explicaciones y el rol del agente. |
| `usuario.rol_agente` | Rol que el agente adopta hacia este usuario: chef principal, guia o sous-chef, derivado de usuario.nivel_cocina. |
| `usuario.estado_actual.estres` | Señal en vivo del estrés del usuario durante la cocción; cuando es alto, las respuestas se acortan. |
| `usuario.estado_actual.manos_ocupadas` | Booleano que indica que el usuario tiene las manos ocupadas, sesgando hacia instrucciones cortas y sin manos. |
| `usuario.estado_actual.prefiere_respuestas_cortas` | Preferencia booleana del usuario por respuestas escuetas. |
| `servicio.plato_deseado` | El plato que el usuario quiere cocinar, capturado a partir de la intención. |
| `servicio.personas` | Número de personas a las que debe servir el plato; factor de escala clave para equipamiento/viabilidad. |
| `servicio.ocasion` | Estilo de servicio / ocasión de la comida (mapea al requisito funcional F9, estilo de servicio). |
| `servicio.tiempo_disponible_min` | Tiempo de cocción disponible del usuario en minutos (requisito funcional F1). |
| `servicio.presupuesto` | Presupuesto del usuario para el plato/ingredientes (requisito funcional F2). |
| `servicio.restricciones` | Lista de restricciones dietéticas (p. ej. alergias, sin marisco); parte del requisito funcional F3. |
| `servicio.preferencias` | Lista de preferencias gastronómicas blandas; parte del requisito funcional F3. |
| `cocina_disponible.fuentes_calor` | Fuentes de calor disponibles (p. ej. hornillas, horno) usadas para la viabilidad y las comprobaciones de recursos de cada paso. |
| `cocina_disponible.electrodomesticos` | Electrodomésticos disponibles (freidora de aire, microondas, etc.). |
| `cocina_disponible.utensilios` | Utensilios/menaje disponibles (sartenes, bandejas, ollas). |
| `cocina_disponible.capacidades` | Capacidades efectivas (p. ej. tamaño de olla/horno) que limitan la escala y la paralelización. |
| `cocina_disponible.limitaciones` | Limitaciones conocidas de la cocina que restringen el plan. |
| `ingredientes.en_casa` | Ingredientes que el usuario ya tiene en casa. |
| `ingredientes.faltantes` | Ingredientes que todavía faltan y que podrían necesitarse del mercado. |
| `ingredientes.confirmados_finales` | Conjunto final y confirmado de ingredientes usado para la comprobación de preparación del handoff. |
| `mercado.necesita_ir` | Booleano: si es necesario un viaje al mercado. |
| `mercado.estado` | Subestado del mercado: no_iniciado, en_curso, finalizado, etc. |
| `mercado.lista_compra` | Lista de la compra inteligente con prioridad, rol, sustitutos e impacto-si-falta. |
| `mercado.comprado` | Artículos efectivamente comprados en el mercado. |
| `mercado.no_encontrado` | Artículos que el usuario no pudo encontrar, lo que activa la sustitución. |
| `mercado.sustituciones` | Sustituciones decididas durante la fase de mercado. |
| `mercado.presupuesto_afectado` | Indicador booleano de que los eventos del mercado afectaron al presupuesto (requisito funcional F2). |
| `viabilidad.estado` | Veredicto de viabilidad culinaria: viable, adaptable o no_viable. |
| `viabilidad.motivos` | Razones que respaldan el veredicto de viabilidad. |
| `viabilidad.riesgos` | Riesgos identificados durante la evaluación de viabilidad. |
| `viabilidad.decision` | Decisión tomada a partir del veredicto de viabilidad (proceder, adaptar, proponer alternativa). |
| `viabilidad.propuesta` | Plato/estrategia alternativa propuesta cuando el original no es viable tal cual. |
| `plan_actual` | La verdad operativa viva: el objeto del plan de cocción actual (versión, receta, estrategia, pasos). |
| `plan_actual.version` | Versión entera monótonamente creciente del plan; se incrementa en cada cambio que afecta al plan (invariante de versionado, §2). |
| `plan_actual.receta_nombre` | Nombre de la receta actual en el plan. |
| `plan_actual.complejidad_global` | Calificación de complejidad global del plan actual. |
| `plan_actual.estrategia_ejecucion` | Estrategia de ejecución del plan (p. ej. por tandas, secuencial). |
| `plan_actual.pasos` | Lista ordenada de objetos de paso de cocción (véase el modelo de paso, §6). |
| `paso.id` | Identificador estable de un paso de cocción dentro de plan_actual.pasos. |
| `paso.estado` | Estado del ciclo de vida del paso: pendiente, en_curso, completado. |
| `paso.criticidad` | Criticidad del paso (alta/media/baja) que gobierna las comprobaciones y confirmaciones (requisitos funcionales F7, F8). |
| `paso.check_in_segundos` | Segundos de silencio permitido antes de una comprobación activa para este paso. |
| `paso.requiere_confirmacion_usuario` | Booleano: el paso necesita confirmación explícita del usuario antes de / mientras se procede (requisito funcional F8). |
| `paso.punto_no_retorno` | Booleano: el paso es un punto de no retorno que requiere confirmación antes de comprometerse (requisito funcional F6). |
| `paso.puede_hacerse_en_paralelo` | Booleano: el paso puede ejecutarse en paralelo con otros, sujeto a la capacidad de la cocina (requisito funcional F5). |
| `paso.requiere` | Requisitos de recursos del paso (p. ej. fuente_calor, utensilios). |
| `paso.riesgos` | Riesgos conocidos del paso, usados para rescates y comprobaciones (requisito funcional F7). |
| `paso.indicadores_exito` | Indicadores de éxito observables del paso. |
| `estado_cocina.paso_actual_id` | Id del paso que se está ejecutando actualmente durante la cocción activa. |
| `estado_cocina.pasos_completados` | Lista de ids de pasos ya completados. |
| `estado_cocina.pasos_pendientes` | Lista de ids de pasos aún no realizados. |
| `estado_cocina.criticidad_paso` | Criticidad del paso activo, reflejada en las decisiones de enrutamiento/comprobación del runtime. |
| `estado_cocina.silencio_permitido_segundos` | Ventana de silencio permitido para el paso activo antes de que se dispare una comprobación (requisito funcional F4). |
| `estado_cocina.ultima_interaccion` | Marca temporal/indicador de la última interacción del usuario, usada para la detección de silencio. |
| `handoff.ready_to_cook` | Único control booleano de entrada a la cocción activa; true solo cuando se cumple cada condición del handoff. |
| `handoff.bloqueantes` | Lista de condiciones de handoff no cumplidas que bloquean la entrada a la cocción activa. |
| `handoff.snapshot_delantal` | Resumen estructurado previo al delantal capturado antes de la cocción activa (requisito funcional F10). |
| `change_log` | Lista duradera y estructurada de decisiones/cambios del plan; cada entrada tiene version, fase, cambio, motivo, impacto. |
| `cooking_log` | Lista duradera y estructurada de eventos de la cocción activa; cada entrada tiene turno, evento, detalle, paso_id, resultado. |
| `messages` | Historial reciente de mensajes conversacionales mantenido para LangGraph; una de las tres capas de memoria, nunca la única fuente de verdad. |
