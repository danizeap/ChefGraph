# Capacidad: Handoff del Delantal

Capability: handoff-delantal

Esta capacidad es responsable de la fase final de pre-cocina (doc maestro NODO 13-15, sección 12): ejecuta la checklist final de confirmación previa al delantal, genera el snapshot estructurado del delantal y controla la entrada a la cocina activa. La cocina activa comienza únicamente cuando se cumplen todas las condiciones del handoff (`handoff.ready_to_cook` es true) y el usuario señala explícitamente que está listo; en caso contrario, la sesión espera o vuelve a la pre-cocina. La capacidad mantiene `handoff.bloqueantes` siempre actualizado.

## Requisitos

### Requisito: Checklist Final de Confirmación Previa al Delantal
El sistema DEBE, antes de permitir el handoff del delantal, verificar que se cumple cada condición requerida de pre-cocina: plato o alternativa confirmada (`servicio.plato_deseado` / `viabilidad.propuesta`), personas (`servicio.personas`), nivel del usuario (`usuario.nivel_cocina`), equipamiento (`cocina_disponible`), ingredientes finales confirmados (`ingredientes.confirmados_finales`), restricciones (`servicio.restricciones`), tiempo y presupuesto considerados (`servicio.tiempo_disponible_min`, `servicio.presupuesto`), una receta viable (`viabilidad.estado` en `viable` o `adaptable`) y un plan generado (`plan_actual` con `plan_actual.pasos` no vacío). Cada condición no cumplida DEBE registrarse como bloqueante en lugar de pasar de forma silenciosa.
> Cubre: F10, F1, F2, F3, F9, design

#### Escenario: Todas las condiciones confirmadas
- **CUANDO** la checklist se ejecuta y cada campo requerido está presente y confirmado (plato/alternativa, `servicio.personas`, `usuario.nivel_cocina`, equipamiento, `ingredientes.confirmados_finales`, `servicio.restricciones`, `servicio.tiempo_disponible_min`, `servicio.presupuesto`, `viabilidad.estado` en {viable, adaptable}, y `plan_actual.pasos` no vacío)
- **ENTONCES** `handoff.bloqueantes` se establece como una lista vacía y se permite a la sesión avanzar a la generación del snapshot

#### Escenario: Equipamiento faltante e ingredientes finales sin confirmar
- **CUANDO** la checklist se ejecuta mientras `ingredientes.confirmados_finales` está vacío y el equipamiento clave de `cocina_disponible` no está confirmado
- **ENTONCES** `handoff.bloqueantes` incluye entradas como `equipamiento_clave_no_confirmado` e `ingredientes_finales_no_confirmados`, `handoff.ready_to_cook` permanece false, y el sistema no avanza a la generación del snapshot

#### Escenario: Viabilidad nunca evaluada
- **CUANDO** la checklist se ejecuta mientras `viabilidad.estado` es null
- **ENTONCES** `handoff.bloqueantes` incluye `viabilidad_no_evaluada` y la sesión se redirige de vuelta al paso de viabilidad de pre-cocina en lugar de al delantal

### Requisito: Generación del Snapshot del Delantal
El sistema DEBE generar un resumen estructurado previo al delantal en `handoff.snapshot_delantal` (NODO 14) una vez que se superan todas las condiciones de la checklist, capturando el plato/alternativa confirmado, las personas, el nivel, el equipamiento, los ingredientes finales, las restricciones, el tiempo/presupuesto, el veredicto de viabilidad y la referencia al plan (`plan_actual.version` y `plan_actual.receta_nombre`). El snapshot DEBE generarse únicamente a partir de campos de estado confirmados y NO DEBE inventar datos que no estén presentes en el estado.
> Cubre: F10, design

#### Escenario: Snapshot construido a partir del estado confirmado
- **CUANDO** la checklist se ha superado con `handoff.bloqueantes` vacío
- **ENTONCES** `handoff.snapshot_delantal` se rellena con el plato confirmado, `servicio.personas`, `usuario.nivel_cocina`, el equipamiento, `ingredientes.confirmados_finales`, `servicio.restricciones`, el tiempo/presupuesto, `viabilidad.estado`, y los valores actuales de `plan_actual.version` y `plan_actual.receta_nombre`

#### Escenario: Salida del snapshot del LLM mal formada
- **CUANDO** el paso de generación del snapshot devuelve JSON inválido o no parseable
- **ENTONCES** `handoff.snapshot_delantal` se deja en null, `handoff.ready_to_cook` permanece false, el fallo se registra en `change_log`, y el sistema reintenta o reporta el bloqueante en lugar de avanzar a la compuerta de readiness

### Requisito: Compuerta Explícita de Readiness hacia la Cocina Activa
El sistema DEBE tratar `handoff.ready_to_cook` como la única compuerta booleana hacia la cocina activa (NODO 15) y DEBE establecerla en true únicamente cuando `handoff.bloqueantes` está vacío Y el usuario ha señalado explícitamente que está listo (p. ej. "delantal puesto", "estoy listo", "apron on"). El enrutamiento hacia la cocina activa DEBE ser decidido por un LLM que analice el mensaje del usuario y el estado actual, en lugar de un `if` booleano clásico. Hasta que ambas condiciones se cumplan, la sesión DEBE esperar o volver a la pre-cocina y `runtime.modo_operacion` DEBE permanecer en `pre_cocina`.
> Cubre: T2, F10, design

#### Escenario: El usuario confirma explícitamente que está listo con todas las condiciones cumplidas
- **CUANDO** `handoff.bloqueantes` está vacío y el usuario dice "delantal puesto" / "estoy listo"
- **ENTONCES** el router LLM resuelve el siguiente nodo como cocina activa, `handoff.ready_to_cook` se establece en true, `fase_actual` transiciona hacia `cocina_activa`, y se permite el cambio de modelo a `strong_realtime` (`runtime.modelo_actual`, `runtime.modo_operacion`)

#### Escenario: El usuario no está listo
- **CUANDO** la checklist se ha superado pero el usuario no ha señalado que está listo (p. ej. hace otra pregunta o dice "todavia no")
- **ENTONCES** el router LLM mantiene la sesión en espera / pre-cocina, `handoff.ready_to_cook` permanece false, `runtime.modo_operacion` permanece en `pre_cocina`, y no se produce ningún cambio de modelo

#### Escenario: El usuario dice estar listo pero quedan bloqueantes
- **CUANDO** el usuario dice "estoy listo" mientras `handoff.bloqueantes` no está vacío
- **ENTONCES** `handoff.ready_to_cook` permanece false, la sesión no se transfiere a la cocina activa, y se informa al usuario de qué bloqueantes deben resolverse primero

#### Escenario: Mensaje del usuario ambiguo o fuera de tema en la compuerta
- **CUANDO** el mensaje del usuario en el punto de handoff es ambiguo o no está relacionado con su disposición (p. ej. "¿y si le pongo más sal?")
- **ENTONCES** el router LLM no lo interpreta como una señal de readiness, `handoff.ready_to_cook` permanece false, y el mensaje se gestiona dentro de la pre-cocina utilizando el contexto conversacional previo de `messages`

### Requisito: Mantenimiento de los Bloqueantes del Handoff
El sistema DEBE mantener `handoff.bloqueantes` como la lista autoritativa y actualizada de condiciones del handoff no cumplidas, recalculándola cada vez que se ejecuta la checklist y eliminando entradas a medida que las condiciones se cumplen. `handoff.bloqueantes` DEBE estar no vacío siempre que `handoff.ready_to_cook` sea false debido a condiciones no cumplidas, y vacío siempre que todas las condiciones se cumplan.
> Cubre: F10, design

#### Escenario: Bloqueante eliminado tras aportar el usuario los datos faltantes
- **CUANDO** una checklist previa registró `ingredientes_finales_no_confirmados` y el usuario confirma posteriormente `ingredientes.confirmados_finales`
- **ENTONCES** la checklist se vuelve a ejecutar y elimina esa entrada de `handoff.bloqueantes`, dejando únicamente las condiciones que aún no se cumplen

#### Escenario: Bloqueantes coherentes con el flag de readiness
- **CUANDO** `handoff.ready_to_cook` es false porque hay condiciones no cumplidas
- **ENTONCES** `handoff.bloqueantes` no está vacío y enumera cada condición no cumplida, de modo que el flag y la lista de bloqueantes nunca se contradicen

### Requisito: La Invalidación del Plan Restablece el Readiness
El sistema DEBE restablecer `handoff.ready_to_cook` a false y repoblar `handoff.bloqueantes` siempre que un cambio que afecte al plan invalide una condición del handoff previamente satisfecha (p. ej. una sustitución de mercado, un cambio de viabilidad o una nueva versión del plan), conforme al principio central de versionado e invalidación (§2). Un snapshot obsoleto DEBE regenerarse en lugar de reutilizarse.
> Cubre: F10, design

#### Escenario: Sustitución de mercado después de haber alcanzado el readiness
- **CUANDO** `handoff.ready_to_cook` era true pero una sustitución actualiza `ingredientes.confirmados_finales` / `mercado.sustituciones` e incrementa `plan_actual.version`
- **ENTONCES** `handoff.ready_to_cook` se restablece a false, `handoff.bloqueantes` se recalcula (p. ej. `ingredientes_finales_no_confirmados`), el cambio se registra en `change_log`, y debe generarse un nuevo `handoff.snapshot_delantal` antes de volver a entrar en la compuerta de readiness

#### Escenario: Viabilidad degradada a no_viable
- **CUANDO** una reevaluación establece `viabilidad.estado` en `no_viable` después de que existiera un snapshot
- **ENTONCES** `handoff.ready_to_cook` se restablece a false, `handoff.bloqueantes` incluye un bloqueante de viabilidad, y la sesión se redirige de vuelta a la adaptación de pre-cocina en lugar de a la cocina activa
