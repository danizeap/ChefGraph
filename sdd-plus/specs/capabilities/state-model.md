# Capacidad: Modelo de Estado Vivo

Capability: state-model

Esta capacidad es la propietaria de la única fuente de verdad de una sesión de ChefGraph: el estado JSON vivo, mutable y versionado (doc maestro §5), el modelo de paso de cocción individual (§6), la memoria conversacional de tres capas (`messages`, `plan_actual` y el par `change_log`/`cooking_log`, §11) y el invariante transversal de versionado (§2) que toda modificación que afecte al plan debe mantener de forma atómica. Define la forma, los nombres de los campos y las reglas de integridad; otras capacidades mutan este estado, pero deben respetar los invariantes definidos aquí.

## Requisitos

### Requisito: Forma Canónica del Estado Vivo
El sistema DEBE representar la sesión completa como un único objeto JSON vivo, estructurado y tipado, que contenga exactamente las secciones de nivel superior `fase_actual`, `runtime`, `usuario`, `servicio`, `cocina_disponible`, `ingredientes`, `mercado`, `viabilidad`, `plan_actual`, `estado_cocina`, `handoff`, `datos_pendientes`, `change_log`, `cooking_log` y `messages`, con los nombres de campo y el anidamiento definidos en el glosario. La forma canónica DEBE incluir explícitamente los campos anidados de los que dependen otras capacidades: `usuario.estado_actual.estres`, `usuario.estado_actual.manos_ocupadas`, `usuario.estado_actual.prefiere_respuestas_cortas`, `usuario.detalle_explicacion`, `handoff.bloqueantes` y `handoff.condiciones_cumplidas`.
> Cubre: F1, F2, F3, F4, F9, design

#### Escenario: Una sesión nueva inicializa el esqueleto completo del estado
- **CUANDO** comienza una nueva sesión de ChefGraph antes de procesar cualquier mensaje del usuario
- **ENTONCES** el estado vivo existe con todas las secciones de nivel superior presentes, `fase_actual` es igual a `"pre_cocina"`, `runtime.modelo_actual` es igual a `"small_fast"`, `runtime.modo_operacion` es igual a `"pre_cocina"`, `plan_actual.version` es igual a `1`, `handoff.ready_to_cook` es igual a `false`, y `datos_pendientes`, `handoff.bloqueantes`, `handoff.condiciones_cumplidas`, `change_log`, `cooking_log` y `messages` son listas vacías.

#### Escenario: Los subcampos del estado de cocción del usuario existen con valores por defecto seguros
- **CUANDO** una nueva sesión se inicializa antes de que haya comenzado cualquier cocción
- **ENTONCES** `usuario.estado_actual.estres` es `null`, `usuario.estado_actual.manos_ocupadas` es `false` y `usuario.estado_actual.prefiere_respuestas_cortas` es `false`, de modo que los consumidores de cocción activa (F4) siempre leen un valor presente y bien tipado en lugar de un campo ausente.

#### Escenario: Los campos del contexto de servicio se rellenan a partir de la extracción sin inventar datos
- **CUANDO** el usuario indica "risotto para 6, con poco tiempo, presupuesto de unos 30, sin marisco"
- **ENTONCES** `servicio.plato_deseado`, `servicio.personas`, `servicio.tiempo_disponible_min`, `servicio.presupuesto` y `servicio.restricciones` se actualizan con los valores indicados, y cualquier campo que el usuario no haya indicado conserva su valor anterior (por ejemplo, `null` o lista vacía) en lugar de ser fabricado.

#### Escenario: La validación del estado rechaza un objeto estructuralmente inválido
- **CUANDO** una actualización intenta establecer `plan_actual` en un valor al que le falta el campo `version`, o establece `fase_actual` en un valor fuera de las fases permitidas
- **ENTONCES** la actualización se rechaza, se conserva el estado válido anterior y se registra un bloqueante o un error en lugar de persistir un estado malformado.

### Requisito: Integridad del Modelo de Paso de Cocción
El sistema DEBE representar cada entrada de `plan_actual.pasos` como un objeto de paso que contenga, como mínimo, `id`, `nombre`, `descripcion`, `estado`, `complejidad`, `tiempo_estimado_min`, `atencion`, `criticidad`, `check_in_segundos`, `requiere_intervencion_activa`, `requiere_confirmacion_usuario`, `punto_no_retorno`, `requiere`, `puede_hacerse_en_paralelo`, `riesgos` e `indicadores_exito`.
> Cubre: F5, F6, F7, F8, design

#### Escenario: El paso generado incluye los metadatos completos de criticidad
- **CUANDO** se genera un paso del plan como "Saltear camarones"
- **ENTONCES** el objeto de paso incluye su `criticidad`, `check_in_segundos`, `punto_no_retorno`, `requiere_confirmacion_usuario`, `puede_hacerse_en_paralelo`, los recursos en `requiere`, `riesgos` e `indicadores_exito`, de modo que el silencio, la paralelización, los puntos de no retorno y las confirmaciones obligatorias puedan gobernarse a partir del propio paso.

#### Escenario: Un paso con metadatos críticos ausentes se trata como crítico-seguro
- **CUANDO** se produce un paso sin `criticidad` ni `check_in_segundos` (por ejemplo, porque el generador de planes los omitió)
- **ENTONCES** el sistema normaliza el paso estableciendo `criticidad` por defecto en `"alta"` y habilitando un check-in activo, sin establecer nunca por defecto un comportamiento de "espera" de baja atención para un paso no especificado.

#### Escenario: Los pasos paralelizables respetan la capacidad de la cocina
- **CUANDO** dos pasos tienen ambos `puede_hacerse_en_paralelo` igual a `true`, pero `cocina_disponible.capacidades` no puede soportar su ejecución simultánea
- **ENTONCES** los pasos se secuencian en lugar de presentarse como simultáneos, y la capacidad limitante se registra como el motivo.

### Requisito: Memoria Conversacional de Tres Capas
El sistema DEBE mantener la memoria conversacional a través de tres capas distintas — `messages` (historial reciente del diálogo), `plan_actual` (verdad operativa actual) y el `change_log` estructurado junto con `cooking_log` (registro duradero de decisiones, cambios e incidencias) — y NO DEBE depender únicamente de `messages` para recuperar el historial del plan o de las decisiones.
> Cubre: T4, design

#### Escenario: Las decisiones sobreviven más allá de la ventana de mensajes
- **CUANDO** la conversación crece lo suficiente como para que los turnos iniciales queden fuera de la ventana reciente de `messages` y el usuario pregunta más tarde "¿por qué cambiamos a panceta?"
- **ENTONCES** la respuesta puede reconstruirse a partir de una entrada de `change_log` que registra la sustitución, su `motivo` y su `impacto`, sin depender de los mensajes descartados.

#### Escenario: Una incidencia de cocción activa se registra en el registro de cocción
- **CUANDO** durante la cocción activa el usuario informa de que "se quemó el ajo" y el plan se ajusta
- **ENTONCES** se añade una entrada de `cooking_log` que captura el `turno`, el `evento`, el `detalle`, el `paso_id` afectado y el `resultado`, además de cualquier entrada de `change_log` por el cambio del plan.

#### Escenario: Las capas de memoria se mantienen mutuamente consistentes
- **CUANDO** `plan_actual` es actualizado por cualquier nodo
- **ENTONCES** la capa que registra por qué se produjo el cambio (`change_log`, y `cooking_log` durante la cocción activa) se actualiza en el mismo paso lógico, de modo que ningún cambio del plan exista sin un registro de decisión correspondiente.

### Requisito: Invariante de Versionado ante Cambios del Plan
El sistema DEBE, ante todo cambio que afecte al plan de cocción, de forma atómica: (1) actualizar `plan_actual` e incrementar `plan_actual.version`, (2) añadir una entrada de `change_log` que referencie esa nueva versión, (3) añadir una entrada de `cooking_log` cuando el cambio se produzca durante la cocción activa y (4) establecer `handoff.ready_to_cook` en `false` (registrando los `handoff.bloqueantes` pertinentes) cuando el cambio invalide el plan previamente aprobado.
> Cubre: F6, F7, T4, design

#### Escenario: Una sustitución en el mercado incrementa la versión y registra el cambio
- **CUANDO** en el mercado el usuario no encuentra chorizo y acepta panceta, modificando la receta
- **ENTONCES** `plan_actual.version` se incrementa, se añade una entrada de `change_log` con la nueva `version`, `fase`, `cambio`, `motivo` e `impacto`, no se añade ninguna entrada de `cooking_log` (aún no hay cocción activa) y, debido a que el conjunto de ingredientes cambió, `handoff.ready_to_cook` se establece en `false` para que la viabilidad se reevalúe antes del delantal.

#### Escenario: Un rescate a mitad de cocción actualiza el plan, el registro de cambios y el registro de cocción de forma conjunta
- **CUANDO** durante la cocción activa un rescate (por ejemplo, una salsa aguada) modifica un paso
- **ENTONCES** `plan_actual.version` se incrementa, se añade una entrada de `change_log` y se añade una entrada de `cooking_log` en la misma actualización, de modo que el plan, el registro de decisión y el registro de incidencias en vivo avancen todos juntos.

#### Escenario: Un cambio que no invalida no limpia falsamente la disponibilidad
- **CUANDO** un cambio es puramente cosmético para el plan (por ejemplo, reformular la `descripcion` de un paso) y no altera el plato, las personas, el equipamiento, los ingredientes, la viabilidad ni la estructura de los pasos
- **ENTONCES** `plan_actual.version` y `change_log` se actualizan igualmente, pero `handoff.ready_to_cook` se deja sin cambios, de modo que una edición trivial no obligue innecesariamente al usuario a repasar de nuevo la lista de verificación del handoff.

#### Escenario: Una actualización parcial fallida no deja el estado inconsistente
- **CUANDO** se calcula un cambio del plan, pero la adición de la entrada de `change_log` falla a mitad de camino
- **ENTONCES** la actualización se revierte de modo que `plan_actual.version`, `change_log` y (cuando corresponda) `cooking_log` nunca diverjan — nunca existe un `plan_actual.version` incrementado sin su entrada de `change_log` correspondiente.

### Requisito: Estado de Control de Disponibilidad del Handoff
El sistema DEBE mantener `handoff.ready_to_cook` como la única compuerta booleana DETERMINISTA hacia la cocción activa, establecerla en `true` solo cuando se cumplan todas las condiciones del handoff y, en caso contrario, mantenerla en `false` con los elementos no cumplidos listados en `handoff.bloqueantes` y los elementos cumplidos reflejados en `handoff.condiciones_cumplidas`, y almacenar el resumen estructurado previo al delantal en `handoff.snapshot_delantal`. Esta compuerta NO es una decisión de enrutamiento de un LLM: un LLM se usa únicamente para clasificar si un mensaje del usuario es una señal de disponibilidad (propiedad de handoff-delantal / llm-routing), nunca para decidir si la compuerta en sí está abierta.
> Cubre: F10, design

#### Escenario: Cumplir todas las condiciones cambia la compuerta a verdadero con un snapshot almacenado
- **CUANDO** el plato/alternativa, las personas, el nivel, el equipamiento, los ingredientes finales, las restricciones, el tiempo/presupuesto, la viabilidad, el plan y la confirmación de que el usuario está listo se cumplen todos
- **ENTONCES** `handoff.snapshot_delantal` se rellena con el resumen estructurado previo al delantal, `handoff.bloqueantes` queda vacío, cada condición cumplida se lista en `handoff.condiciones_cumplidas` y `handoff.ready_to_cook` se establece en `true`.

#### Escenario: Una condición ausente mantiene la compuerta cerrada y nombra los bloqueantes
- **CUANDO** el equipamiento clave no está confirmado y la viabilidad no ha sido evaluada en el momento en que el usuario dice "delantal puesto"
- **ENTONCES** `handoff.ready_to_cook` permanece en `false`, `handoff.bloqueantes` contiene las condiciones no cumplidas (por ejemplo, `"equipamiento_clave_no_confirmado"`, `"viabilidad_no_evaluada"`), `handoff.condiciones_cumplidas` las omite y se rechaza la transición a la cocción activa.

### Requisito: Estado de Modo y Modelo de Ejecución
El sistema DEBE rastrear el modo de operación y el modelo activos en `runtime.modo_operacion` y `runtime.modelo_actual`, y DEBE cambiarlos de los valores de precocción a los valores de cocción activa solo después de que `handoff.ready_to_cook` sea `true`.
> Cubre: design

#### Escenario: El estado del modelo avanza solo después de un handoff válido
- **CUANDO** `handoff.ready_to_cook` pasa a ser `true` y se ejecuta el nodo de cambio de modelo
- **ENTONCES** `runtime.modelo_actual` pasa a ser `"strong_realtime"` y `runtime.modo_operacion` pasa a ser `"cocina_activa"`, y el cambio se refleja en el estado vivo.

#### Escenario: Sin cambio prematuro al runtime de cocción activa
- **CUANDO** `handoff.ready_to_cook` sigue siendo `false`
- **ENTONCES** `runtime.modo_operacion` permanece en `"pre_cocina"` y `runtime.modelo_actual` permanece en `"small_fast"`, independientemente de cualquier mensaje del usuario.

### Requisito: Única Fuente de Verdad para la Semántica del Plan y la Memoria
Esta capacidad DEBE ser la única fuente de verdad del invariante de versionado ante cambios del plan, de la forma de la entrada de `change_log` (`version`, `fase`, `cambio`, `motivo`, `impacto`), de la forma de la entrada de `cooking_log` (`turno`, `evento`, `detalle`, `paso_id`, `resultado`) y de la lista de disparadores de invalidación de disponibilidad (un cambio en el plato, las personas, el equipamiento, los ingredientes finales, la viabilidad o la estructura de los pasos). Otras capacidades (viability-evaluation, market-loop, handoff-delantal, active-cooking) DEBEN referenciar estas definiciones en lugar de reformularlas con campos o disparadores divergentes.
> Cubre: T4, design

#### Escenario: Otras capacidades no redefinen el invariante
- **CUANDO** cualquier capacidad registra un cambio del plan o una entrada de registro
- **ENTONCES** utiliza los nombres de campo y la lista de disparadores definidos aquí, de modo que una sustitución en el mercado y un rescate a mitad de cocción produzcan entradas de `change_log` de la misma forma y apliquen la misma regla de invalidación de disponibilidad

### Requisito: Derivación de la Ventana de Silencio
El sistema DEBE derivar `estado_cocina.silencio_permitido_segundos` para el paso activo a partir del `paso.check_in_segundos` de ese paso, aplicando el valor por defecto crítico-seguro cuando el valor de origen esté ausente, de modo que los dos campos nunca diverjan de forma independiente.
> Cubre: F4, design

#### Escenario: La ventana de silencio sigue al paso activo
- **CUANDO** el paso activo está establecido y su `paso.check_in_segundos` es `60`
- **ENTONCES** `estado_cocina.silencio_permitido_segundos` pasa a ser `60`, y si `paso.check_in_segundos` está ausente para un paso marcado como crítico, la ventana recurre al valor por defecto crítico-seguro en lugar de quedar sin establecer
