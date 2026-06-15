# Capacidad: Guía de Cocina Activa

Capability: active-cooking

Esta capacidad es responsable de todo lo que ocurre después del traspaso del delantal: cambiar el runtime al modelo realtime potente, guiar al usuario paso a paso usando el modelo por paso (criticidad, atención, segundos de check-in, intervención, confirmación, punto de no retorno, paralelizabilidad, riesgos e indicadores de éxito), mantener al día las tres capas de memoria y enrutar cada turno de cocina activa (explicación, siguiente paso, espera, check-in, rescate, adaptación, punto de no retorno, confirmación crítica, cierre). Distingue el silencio simple del silencio crítico, de modo que los pasos de baja atención se dejan en paz mientras que los pasos críticos disparan check-ins activos.

## Requisitos

### Requisito: Cambio de Modelo y Modo a Cocina Activa
El sistema DEBE cambiar el runtime al modelo realtime potente y al modo de cocina activa solo después de que se satisfaga la barrera del traspaso del delantal, registrando el cambio conceptual en el estado.
> Cubre: design (NODO 16, §10), T4

#### Escenario: El traspaso listo dispara el cambio
- **CUANDO** `handoff.ready_to_cook` es `true` y la sesión entra en cocina activa
- **ENTONCES** `runtime.modelo_actual` se establece en `strong_realtime`, `runtime.modo_operacion` se establece en `cocina_activa` y `fase_actual` pasa a ser `cocina_activa`

#### Escenario: El cambio se rechaza mientras el traspaso no está listo
- **CUANDO** la sesión intenta entrar en cocina activa mientras `handoff.ready_to_cook` es `false` (p. ej. `handoff.bloqueantes` no está vacío)
- **ENTONCES** el runtime permanece en `small_fast` / `pre_cocina`, no se produce ninguna guía de cocina activa y las condiciones no cumplidas en `handoff.bloqueantes` se muestran al usuario

### Requisito: Guía Paso a Paso a Partir del Modelo de Paso
El sistema DEBE guiar el paso activo usando los campos canónicos del paso, adaptando la profundidad al nivel y rol del usuario y acortando la salida cuando el usuario está estresado o tiene las manos ocupadas.
> Cubre: F4, F8, design (NODO 17, §6)

#### Escenario: Se produce guía para el paso activo
- **CUANDO** el paso activo `estado_cocina.paso_actual_id` apunta a un paso en `plan_actual.pasos`
- **ENTONCES** la respuesta refleja la `paso.criticidad`, `paso.requiere`, `paso.riesgos` y `paso.indicadores_exito` de ese paso, y la profundidad de la explicación coincide con `usuario.nivel_cocina` y `usuario.rol_agente`

#### Escenario: La salida se acorta bajo estrés o con las manos ocupadas
- **CUANDO** `usuario.estado_actual.estres` es alto, `usuario.estado_actual.manos_ocupadas` es `true` o `usuario.estado_actual.prefiere_respuestas_cortas` es `true`
- **ENTONCES** la guía es escueta y manos libres, omitiendo detalles no esenciales mientras se preservan los indicadores de éxito del paso y cualquier advertencia de riesgo crítico

#### Escenario: El id del paso activo no existe en el plan
- **CUANDO** `estado_cocina.paso_actual_id` no coincide con ningún `paso.id` en `plan_actual.pasos`
- **ENTONCES** el sistema no inventa un paso, informa de que falta el paso activo y vuelve a derivar el paso activo a partir de `estado_cocina.pasos_pendientes` en lugar de adivinar

### Requisito: Captura del Estado de Cocina del Usuario
El sistema DEBE capturar el estado de cocina en vivo del usuario en `usuario.estado_actual` (`estres`, `manos_ocupadas`, `prefiere_respuestas_cortas`) a partir de la conversación durante la cocina activa, para que la guía pueda adaptarse a él (F4).
> Cubre: F4, design (§5 usuario.estado_actual)

#### Escenario: Manos ocupadas detectadas a partir del mensaje
- **CUANDO** el usuario dice algo como "tengo las manos llenas" o "no puedo escribir mucho ahora"
- **ENTONCES** `usuario.estado_actual.manos_ocupadas` se establece en `true` (o `prefiere_respuestas_cortas` en `true`), y la guía posterior se acorta en consecuencia

#### Escenario: Señal de estrés capturada
- **CUANDO** el usuario expresa estrés (p. ej. "me estoy agobiando, se me acumula todo")
- **ENTONCES** `usuario.estado_actual.estres` se actualiza para reflejar el estrés elevado, que el requisito de guía por paso utiliza entonces para acortar y priorizar la salida

### Requisito: Actualizaciones de Memoria y Registro Durante la Cocina Activa
El sistema DEBE mantener coherentes las tres capas de memoria durante la cocina activa, registrando el progreso de los pasos y los eventos sin depender de `messages` como única fuente de verdad.
> Cubre: F7, design (NODO 18, §11), T4

#### Escenario: Se registra un evento de cocina
- **CUANDO** un turno de cocina activa produce un evento relevante (paso completado, incidente, decisión)
- **ENTONCES** se añade una entrada `cooking_log` con `turno`, `evento`, `detalle`, `paso_id` y `resultado`, y se actualiza `estado_cocina.ultima_interaccion`

#### Escenario: Un cambio que afecta al plan durante la cocina se versiona
- **CUANDO** un evento de cocina activa cambia `plan_actual` (p. ej. un rescate o una adaptación altera pasos)
- **ENTONCES** se incrementa `plan_actual.version` y se añade una entrada `change_log` con `version`, `fase`, `cambio`, `motivo` e `impacto`, además de la entrada `cooking_log`

#### Escenario: La contabilidad de los pasos se mantiene coherente
- **CUANDO** un paso pasa a `completado`
- **ENTONCES** su `paso.id` se mueve a `estado_cocina.pasos_completados` y se elimina de `estado_cocina.pasos_pendientes`, sin que ningún id aparezca en ambas listas

### Requisito: Enrutador de Cocina Activa Inferido por LLM
El sistema DEBE elegir el siguiente nodo de cocina activa mediante un LLM que analiza el último mensaje, el paso activo, su criticidad y el registro, en lugar de una comprobación booleana fija.
> Cubre: T2, F7, design (NODO 19, §8)

#### Escenario: El enrutador selecciona una rama a partir de la intención inferida
- **CUANDO** el usuario envía un mensaje durante la cocina activa
- **ENTONCES** el enrutador devuelve JSON con `next_node` (uno de `explicacion_adaptada`, `siguiente_paso`, `esperar`, `checkin_activo`, `rescate_culinario`, `adaptacion_durante_cocina`, `punto_no_retorno`, `confirmacion_critica`, `cierre`), un `reason`, una `urgency` y cualesquiera `updates` de estado

#### Escenario: Se gestiona JSON malformado del enrutador
- **CUANDO** el LLM del enrutador devuelve JSON malformado o no parseable, o un `next_node` fuera del conjunto permitido
- **ENTONCES** el sistema no se bloquea ni avanza a ciegas; repara o vuelve a solicitar la decisión y, si sigue siendo inválida, recurre por defecto a una rama segura que no avance (p. ej. `checkin_activo`) sin marcar ningún paso como completado ni superar un punto de no retorno

### Requisito: Explicación Adaptada al Nivel
El sistema DEBE responder preguntas técnicas sobre el paso actual con una profundidad acorde al nivel de cocina del usuario, y luego volver a la guía del paso.
> Cubre: F4, design (NODO 20)

#### Escenario: La profundidad de la explicación sigue el nivel del usuario
- **CUANDO** el enrutador selecciona `explicacion_adaptada` para una duda técnica
- **ENTONCES** la explicación es paso a paso para principiantes en el caso de `principiante`, confirma los puntos críticos para `intermedio` y es breve y técnica (sous-chef) para `avanzado`, tras lo cual el control vuelve a la guía del paso activo

### Requisito: Finalización y Avance de Paso
El sistema DEBE marcar el paso actual como completado y cargar el siguiente paso pendiente cuando el usuario informe de que el paso está hecho.
> Cubre: F8, design (NODO 21)

#### Escenario: Avanzar al siguiente paso
- **CUANDO** el enrutador selecciona `siguiente_paso`
- **ENTONCES** el `paso.estado` del paso actual pasa a `completado`, su id se registra en `estado_cocina.pasos_completados`, y `estado_cocina.paso_actual_id` junto con `estado_cocina.criticidad_paso` y `estado_cocina.silencio_permitido_segundos` se establecen a partir del siguiente paso pendiente

#### Escenario: Avance rechazado en un paso con barrera de confirmación
- **CUANDO** el usuario intenta avanzar más allá de un paso cuyo `paso.requiere_confirmacion_usuario` es `true` sin haber dado confirmación explícita
- **ENTONCES** el paso no se marca como completado y el sistema solicita la confirmación que falta antes de avanzar

### Requisito: Gestión del Silencio: Esperar vs Check-In Activo
El sistema DEBE distinguir el silencio simple en pasos de baja atención del silencio crítico en pasos críticos, esperando en el primer caso y haciendo un check-in activo en el segundo.
> Cubre: F4, F7, design (NODO 22/23, test case 5)

#### Escenario: Silencio simple en un paso de baja atención
- **CUANDO** se detecta silencio en un paso cuya `paso.criticidad`/atención es baja (p. ej. picar cebolla, hervir agua) y el silencio transcurrido está dentro de `estado_cocina.silencio_permitido_segundos`
- **ENTONCES** el enrutador selecciona `esperar`, no se fuerza ningún check-in, y el sistema actualiza el registro/memoria sin interrumpir al usuario

#### Escenario: Silencio crítico en un paso crítico
- **CUANDO** el silencio en un paso con `estado_cocina.criticidad_paso` alta (p. ej. sellar carne) supera `paso.check_in_segundos` / `estado_cocina.silencio_permitido_segundos`
- **ENTONCES** el enrutador selecciona `checkin_activo`, el sistema pregunta proactivamente por el estado del paso, y el prompt hace referencia a los `paso.riesgos` del paso

#### Escenario: La ventana de silencio ausente recurre a un comportamiento seguro
- **CUANDO** falta `estado_cocina.silencio_permitido_segundos` o el `paso.check_in_segundos` del paso en un paso marcado como crítico
- **ENTONCES** el sistema trata el silencio como crítico y emite un check-in activo en lugar de esperar indefinidamente

### Requisito: Rescate Culinario ante Errores de Cocina
El sistema DEBE gestionar los errores de cocina reportados con una rama de rescate que da instrucciones correctivas breves y actualiza el plan y los registros.
> Cubre: F7, design (NODO 24, test case 4)

#### Escenario: Rescate de ajo quemado
- **CUANDO** el usuario reporta un error de cocina como "se me quemo el ajo" (también: salsa aguada, pasta pasada de cocción, carne poco hecha, sin tiempo)
- **ENTONCES** el enrutador selecciona `rescate_culinario`, la respuesta es breve y correctiva, `plan_actual` se actualiza con `plan_actual.version` incrementado, y tanto `cooking_log` como `change_log` registran el incidente y su resolución antes de volver a la guía del paso

#### Escenario: Un informe de error ambiguo se aclara, no se adivina
- **CUANDO** el usuario reporta un problema de forma demasiado vaga para mapearlo a un rescate conocido (p. ej. "esto se ve raro")
- **ENTONCES** el sistema hace una pregunta aclaratoria breve fundamentada en los `paso.riesgos` del paso activo, en lugar de cometer una acción correctiva irreversible

### Requisito: Adaptación Durante la Cocina
El sistema DEBE adaptar el plan durante la cocina cuando un ingrediente, una técnica o el orden de los pasos deba cambiar, actualizando el plan vivo y los registros.
> Cubre: F5, F7, design (NODO 25)

#### Escenario: Un ingrediente que falta dispara la adaptación durante la cocina
- **CUANDO** el enrutador selecciona `adaptacion_durante_cocina` (p. ej. falta un ingrediente a media cocción)
- **ENTONCES** `plan_actual` se actualiza (ingrediente/técnica/orden cambiados), se incrementa `plan_actual.version`, y una entrada `change_log` más una `cooking_log` capturan la adaptación antes de volver a la guía del paso

#### Escenario: La paralelización respeta la capacidad de la cocina
- **CUANDO** la adaptación considera ejecutar pasos en paralelo y el `paso.puede_hacerse_en_paralelo` de un paso candidato es `true`
- **ENTONCES** la ejecución en paralelo solo se propone si `cocina_disponible.capacidades` y el `paso.requiere` del paso (fuente de calor / utensilios) lo permiten realmente; de lo contrario, los pasos permanecen secuenciales

### Requisito: Confirmación de Punto de No Retorno
El sistema DEBE exigir confirmación explícita antes de cualquier paso marcado como punto de no retorno, y enrutar hacia la barrera de confirmación crítica.
> Cubre: F6, F8, design (NODO 26)

#### Escenario: El punto de no retorno exige confirmación
- **CUANDO** el paso activo o el siguiente tiene `paso.punto_no_retorno` establecido en `true` (p. ej. meter al horno, añadir todo el líquido, cortar una pieza cara)
- **ENTONCES** el enrutador selecciona `punto_no_retorno`, el sistema explica el compromiso irreversible, pide confirmación y transfiere a la barrera de confirmación crítica

#### Escenario: Sin compromiso sin confirmación
- **CUANDO** el usuario aún no ha confirmado explícitamente un paso de punto de no retorno
- **ENTONCES** la acción irreversible no se describe como realizada, el paso no se marca como `completado`, y el sistema sigue reteniendo en la barrera de confirmación

### Requisito: Barrera de Confirmación Crítica
El sistema NO DEBE avanzar más allá de una confirmación crítica hasta que el usuario responda explícitamente.
> Cubre: F8, design (NODO 27)

#### Escenario: La confirmación explícita desbloquea el avance
- **CUANDO** el enrutador está en `confirmacion_critica` y el usuario da un sí/proceder explícito
- **ENTONCES** la confirmación se registra en `cooking_log` y el control vuelve a la guía del paso para que el paso comprometido pueda proceder

#### Escenario: Una no respuesta mantiene la barrera
- **CUANDO** el usuario responde con algo que no es una confirmación explícita (silencio, una pregunta no relacionada o ambigüedad)
- **ENTONCES** el sistema permanece en la barrera de confirmación, no avanza el paso y vuelve a pedir una decisión explícita

### Requisito: Cierre de Sesión
El sistema DEBE cerrar la sesión de cocina activa cuando el plato esté terminado, resumiendo el resultado, los cambios y los consejos para la próxima vez.
> Cubre: design (NODO 28)

#### Escenario: El plato terminado cierra la sesión
- **CUANDO** el enrutador selecciona `cierre` porque el plato está completo
- **ENTONCES** el sistema resume el plato terminado, los cambios realizados (a partir de `change_log`/`cooking_log`), los consejos finales y las mejoras para la próxima vez, y finaliza el flujo de cocina activa

#### Escenario: El cierre prematuro se bloquea
- **CUANDO** se intenta un cierre mientras `estado_cocina.pasos_pendientes` todavía contiene pasos sin completar
- **ENTONCES** el sistema no cierra; informa de los pasos restantes y vuelve a la guía del paso
