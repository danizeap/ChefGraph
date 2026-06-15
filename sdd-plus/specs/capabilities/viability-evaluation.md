# Capacidad: Evaluación de Viabilidad Culinaria

Capability: viability-evaluation

Esta capacidad decide si el plato deseado por el usuario es `viable`, `adaptable` o `no_viable` para su cocina real, teniendo en cuenta las personas, el nivel de cocina, el tiempo, el presupuesto, el equipamiento, los ingredientes y las restricciones. Es deliberadamente no complaciente: cuando el plato resulta poco realista tal cual está, produce una alternativa ejecutable que conserva el espíritu del plato, resuelve los problemas de escala y equipamiento mediante tandas o un cambio de plato, y vuelve al bucle de evaluación tras cualquier adaptación para que el veredicto refleje siempre el plan actual.

## Requisitos

### Requisito: Decisión del Veredicto de Viabilidad
El sistema DEBE evaluar el plato deseado frente al contexto completo del servicio y de la cocina y registrar un único veredicto de viabilidad de `viable`, `adaptable` o `no_viable`, junto con los motivos que lo sustentan, los riesgos identificados y la decisión resultante.
> Cubre: design, F1, F2, F3, F9

#### Escenario: El plato es realizable tal cual está
- **CUANDO** `servicio.plato_deseado`, `servicio.personas`, `usuario.nivel_cocina`, `servicio.tiempo_disponible_min`, `servicio.presupuesto`, `cocina_disponible`, `ingredientes.en_casa` y `servicio.restricciones` permiten en conjunto cocinar el plato sin cambios
- **ENTONCES** el sistema establece `viabilidad.estado` en `viable`, rellena `viabilidad.motivos` y `viabilidad.riesgos`, establece `viabilidad.decision` en una decisión de proceder y deja `viabilidad.propuesta` vacío

#### Escenario: El plato necesita una adaptación acotada
- **CUANDO** el plato todavía puede cocinarse pero solo con ajustes (p. ej. una restricción de `servicio.tiempo_disponible_min`, `servicio.presupuesto`, `servicio.restricciones` o `cocina_disponible.limitaciones`)
- **ENTONCES** el sistema establece `viabilidad.estado` en `adaptable`, registra los factores limitantes en `viabilidad.motivos` y `viabilidad.riesgos`, y establece `viabilidad.decision` en una decisión de adaptar

#### Escenario: Falta contexto requerido para emitir un veredicto
- **CUANDO** un campo necesario para juzgar la viabilidad (como `servicio.personas` o `cocina_disponible.fuentes_calor`) es nulo o está vacío
- **ENTONCES** el sistema no emite un veredicto `viable` con datos incompletos, sino que registra el elemento faltante en `viabilidad.motivos` y reencamina la recopilación de los datos que faltan en lugar de suponerlos

### Requisito: Comprobación de Realismo No Complaciente
El sistema DEBE negarse a confirmar un plato que juzga poco realista para la cocina real y la destreza del usuario, aunque el usuario lo haya solicitado, y DEBE exponer los motivos concretos que lo bloquean en lugar de tranquilizar al usuario.
> Cubre: design, F3

#### Escenario: Un principiante solicita un plato avanzado sin el equipamiento necesario
- **CUANDO** `servicio.plato_deseado` requiere equipamiento ausente en `cocina_disponible.fuentes_calor`/`cocina_disponible.electrodomesticos` (p. ej. Wellington de ternera sin horno) y `usuario.nivel_cocina` es `principiante`
- **ENTONCES** el sistema establece `viabilidad.estado` en `no_viable`, registra el equipamiento faltante y la carencia de destreza en `viabilidad.motivos`, y no declara el plato viable para satisfacer la solicitud

#### Escenario: El usuario insiste en el plato poco realista
- **CUANDO** el usuario insiste en el plato original tras un veredicto `no_viable` y no ha cambiado ningún hecho habilitante en `cocina_disponible` ni en `usuario.nivel_cocina`
- **ENTONCES** el sistema mantiene `viabilidad.estado` en `no_viable`, reitera los motivos que lo bloquean en `viabilidad.motivos`, y sigue ofreciendo la alternativa en `viabilidad.propuesta` en lugar de cambiar a `viable`

### Requisito: Control de Escala y Equipamiento mediante la KB de equipment_rules
El sistema DEBE consultar la base de conocimiento equipment_rules para el tipo de plato y aplicar sus umbrales de riesgo de escala y sus requisitos frente a `servicio.personas` y `cocina_disponible.capacidades` para detectar problemas de escala y de equipamiento.
> Cubre: T1, F5

#### Escenario: La escala supera la capacidad para un tipo de plato conocido
- **CUANDO** `servicio.plato_deseado` coincide con un `plato_tipo` de equipment_rules (p. ej. risotto) cuyo umbral de `riesgo_escala` se supera porque `servicio.personas` es alto y `cocina_disponible.capacidades` indica una olla pequeña con una única `cocina_disponible.fuentes_calor`
- **ENTONCES** el sistema señala el problema de escala en `viabilidad.riesgos`, establece `viabilidad.estado` en `adaptable` o `no_viable`, y obtiene alternativas candidatas de las `alternativas` de la entrada de la KB

#### Escenario: El tipo de plato no está presente en la KB de equipment_rules
- **CUANDO** `servicio.plato_deseado` no coincide con ningún `plato_tipo` de la KB de equipment_rules
- **ENTONCES** el sistema produce igualmente un veredicto a partir del contexto general, registra en `viabilidad.motivos` que no se aplicó ninguna regla de equipamiento específica, y no falla ni fabrica una entrada de la KB

### Requisito: Propuesta de Alternativa Ejecutable
Cuando el veredicto es `adaptable` o `no_viable`, el sistema DEBE proponer una alternativa concreta y ejecutable que preserve el espíritu del plato original, registrándola en `viabilidad.propuesta`, y DEBE preferir una estrategia por tandas/secuencial cuando el problema es de escala y un cambio de plato cuando el plato es fundamentalmente imposible.
> Cubre: design, F5

#### Escenario: El problema de escala se resuelve por tandas
- **CUANDO** `viabilidad.riesgos` indica un problema de escala frente a la capacidad (p. ej. risotto para 10 con una olla pequeña y un solo fuego)
- **ENTONCES** el sistema escribe una estrategia por tandas o secuencial en `viabilidad.propuesta` que conserva el plato original, apta para `plan_actual.estrategia_ejecucion` en la siguiente versión del plan

#### Escenario: El plato es fundamentalmente imposible, cambiar el plato
- **CUANDO** el plato no puede producirse en absoluto en la cocina disponible (p. ej. falta un elemento estructural o un electrodoméstico esencial y no es sustituible)
- **ENTONCES** el sistema escribe un plato alternativo en `viabilidad.propuesta` que conserva el espíritu del original y explica en `viabilidad.motivos` por qué se descartó el original

#### Escenario: Veredicto no viable sin alternativa
- **CUANDO** el sistema llega a un veredicto `no_viable` pero no ha producido ninguna alternativa
- **ENTONCES** `viabilidad.propuesta` NO DEBE quedar vacío; el sistema debe aportar una alternativa ejecutable o escalar la condición de alternativa faltante en lugar de devolver un callejón sin salida

### Requisito: Bucle de Reevaluación tras la Adaptación
Tras una adaptación o un cambio que afecte al plan, el sistema DEBE volver a ejecutar la evaluación de viabilidad frente al plan y el contexto actualizados, y DEBE registrar cualquier resultado que afecte al plan en el registro de cambios duradero.
> Cubre: design

#### Escenario: La rama de adaptación vuelve al bucle de evaluación
- **CUANDO** el paso de adaptación produce un plato o una estrategia revisados en `viabilidad.propuesta` y el plan se actualiza
- **ENTONCES** el sistema reevalúa la viabilidad frente al nuevo `plan_actual` y `cocina_disponible`, actualizando `viabilidad.estado`, `viabilidad.motivos` y `viabilidad.riesgos` en lugar de confiar en el veredicto anterior

#### Escenario: Cambios en el mercado invalidan un veredicto viable previo
- **CUANDO** eventos del mercado (p. ej. a través de `mercado.sustituciones` o `mercado.presupuesto_afectado`) alteran `ingredientes.confirmados_finales` o el presupuesto tras un veredicto `viable` previo
- **ENTONCES** el sistema reevalúa la viabilidad, actualiza `viabilidad.estado` en consecuencia, y añade una entrada de `change_log` (con `version`, `fase`, `cambio`, `motivo`, `impacto`) que captura el resultado de la reevaluación

### Requisito: Análisis Robusto de la Salida de Viabilidad
El sistema DEBE tolerar una salida del modelo mal formada o incompleta al producir el veredicto de viabilidad y NO DEBE escribir nunca un veredicto inválido en `viabilidad.estado`.
> Cubre: design

#### Escenario: El modelo devuelve JSON mal formado
- **CUANDO** el paso de evaluación de viabilidad devuelve texto que no es JSON válido u omite claves requeridas (estado, motivos, riesgos, decision, propuesta)
- **ENTONCES** el sistema repara o rechaza la salida, reintenta o registra un motivo de fallo de análisis en `viabilidad.motivos`, y deja `viabilidad.estado` sin cambios en lugar de establecerlo en un valor no reconocido

#### Escenario: El modelo devuelve un valor de veredicto fuera de dominio
- **CUANDO** el veredicto analizado para `viabilidad.estado` no es ninguno de `viable`, `adaptable` o `no_viable`
- **ENTONCES** el sistema rechaza el valor, no lo confirma, y trata el resultado como un fallo de análisis que requiere reintento o escalado
