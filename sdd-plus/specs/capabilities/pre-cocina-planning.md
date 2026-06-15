# Capacidad: Pre-Cooking Planning

Capability: pre-cocina-planning

Esta capacidad es responsable de la Fase 1 (pre-cocina) de ChefGraph: convierte un deseo culinario en texto libre en un estado de planificación estructurado y validado. Captura la intención, recopila el contexto del servicio (personas, ocasión, tiempo, presupuesto, restricciones, preferencias), perfila al usuario y elige el rol del agente, inventaría la cocina y los ingredientes disponibles en casa, materializa el JSON vivo inicial y produce un plan provisional. Todos los nodos conversacionales utilizan el patrón de dos pasos chat + extracción estructurada y operan bajo `fase_actual = pre_cocina` con `runtime.modo_operacion = pre_cocina` y `runtime.modelo_actual = small_fast`.

## Requisitos

### Requisito: Capturar la Intención Culinaria
El sistema DEBE capturar el plato que el usuario quiere cocinar a partir de lenguaje natural y registrarlo en `servicio.plato_deseado` sin inventar detalles que el usuario no haya indicado.
> Cubre: T4, structured-JSON

#### Escenario: Plato indicado en el mensaje inicial
- **CUANDO** el usuario comienza con "Quiero hacer risotto para 6 personas, tengo poco tiempo"
- **ENTONCES** `servicio.plato_deseado` se establece con el plato de risotto y cualquier otro campo claramente indicado (p. ej. `servicio.personas`) PUEDE capturarse, mientras que los campos no indicados permanecen en sus valores por defecto nulos/vacíos

#### Escenario: Intención ambigua o ausente
- **CUANDO** el mensaje del usuario no contiene ningún plato identificable (p. ej. "no se que cocinar")
- **ENTONCES** `servicio.plato_deseado` permanece nulo, el extractor no inventa ningún plato y el agente formula una pregunta aclaratoria sobre la intención antes de avanzar de nodo

### Requisito: Recopilar el Contexto del Servicio
El sistema DEBE recopilar y almacenar los campos de contexto del servicio `servicio.personas`, `servicio.ocasion`, `servicio.tiempo_disponible_min`, `servicio.presupuesto`, `servicio.restricciones` y `servicio.preferencias` a partir de la conversación.
> Cubre: F1, F2, F3, F9, structured-JSON

#### Escenario: Contexto completo proporcionado
- **CUANDO** el usuario indica personas, ocasión, tiempo disponible, presupuesto, una alergia y una preferencia
- **ENTONCES** `servicio.personas`, `servicio.ocasion`, `servicio.tiempo_disponible_min`, `servicio.presupuesto` se rellenan, la alergia se añade a `servicio.restricciones` y la preferencia se añade a `servicio.preferencias`

#### Escenario: Una restricción nunca debe descartarse de forma silenciosa
- **CUANDO** el usuario menciona una restricción dietética (p. ej. "soy alergico a los mariscos") en cualquier turno de pre-cocina
- **ENTONCES** la restricción se registra en `servicio.restricciones` y se conserva a lo largo de los nodos posteriores; si un mensaje posterior entrara en conflicto con ella, el conflicto se expone en lugar de descartarse

#### Escenario: Contexto parcial con campos críticos ausentes
- **CUANDO** el usuario indica el plato y las personas pero omite el tiempo y el presupuesto
- **ENTONCES** los campos proporcionados se almacenan, `servicio.tiempo_disponible_min` y `servicio.presupuesto` permanecen nulos, y los campos críticos ausentes se registran para su seguimiento (p. ej. anotados para un seguimiento posterior / `handoff.bloqueantes`) en lugar de adivinarse

### Requisito: Capturar el Estilo de Servicio
El sistema DEBE modelar el estilo de servicio (F9) de forma explícita como la combinación de `servicio.ocasion` y `servicio.preferencias`, capturando cómo se va a servir el plato (p. ej. cena informal entre semana, cena formal, lote de meal-prep) y permitiendo que influya en la complejidad y la presentación del plan.
> Cubre: F9, structured-JSON

#### Escenario: Una ocasión formal moldea el plan
- **CUANDO** el usuario dice "es para una cena formal con invitados"
- **ENTONCES** `servicio.ocasion` registra la ocasión formal, se conserva a lo largo de los nodos y está disponible para la generación del plan a fin de influir en `plan_actual.complejidad_global` / la presentación, de modo que F9 viene impulsado por un campo concreto en lugar de solo estar implícito

#### Escenario: Estilo de servicio ausente, valores por defecto sin fabricación
- **CUANDO** el usuario nunca indica una ocasión ni un estilo de servicio
- **ENTONCES** `servicio.ocasion` permanece nulo y `servicio.preferencias` permanece vacío, y el agente PUEDE preguntar una vez pero no inventa un nivel de formalidad

### Requisito: Perfilar al Usuario y Derivar el Rol del Agente
El sistema DEBE capturar el nivel de cocina autodeclarado por el usuario en `usuario.nivel_cocina` y derivar `usuario.rol_agente` (chef principal, guia o sous-chef) a partir de él.
> Cubre: design

#### Escenario: El nivel determina el rol del agente
- **CUANDO** el usuario indica `usuario.nivel_cocina = principiante`
- **ENTONCES** `usuario.rol_agente` se establece en un rol orientador (p. ej. chef principal / guia) apropiado para un principiante, que rige la profundidad de las explicaciones posteriores

#### Escenario: Nivel aún no proporcionado
- **CUANDO** el usuario no ha indicado su nivel de cocina
- **ENTONCES** `usuario.nivel_cocina` permanece nulo, `usuario.rol_agente` no se fabrica y el agente solicita el nivel antes de basarse en una decisión que dependa del rol

### Requisito: Inventariar la Cocina Disponible
El sistema DEBE inventariar la cocina del usuario en `cocina_disponible.fuentes_calor`, `cocina_disponible.electrodomesticos`, `cocina_disponible.utensilios`, `cocina_disponible.capacidades` y `cocina_disponible.limitaciones`, formulando preguntas relevantes para el plato.
> Cubre: F5, structured-JSON

#### Escenario: Equipamiento capturado para el plato objetivo
- **CUANDO** el plato es risotto y el usuario indica una hornilla y una olla pequeña
- **ENTONCES** `cocina_disponible.fuentes_calor` incluye la hornilla, `cocina_disponible.utensilios`/`cocina_disponible.capacidades` registran la olla pequeña y su capacidad, y estos valores quedan disponibles para las comprobaciones posteriores de viabilidad y paralelización

#### Escenario: Equipamiento clave ausente
- **CUANDO** el plato suele necesitar un horno (p. ej. Beef Wellington) y el usuario indica que no tiene horno, solo una sartén
- **ENTONCES** la ausencia se registra en `cocina_disponible.limitaciones` y la fuente de calor faltante se refleja en `cocina_disponible.fuentes_calor`, señalando una restricción que el plan debe respetar en lugar de asumir que existe un horno

### Requisito: Inventariar los Ingredientes en Casa
El sistema DEBE registrar los ingredientes que el usuario ya tiene en `ingredientes.en_casa` y derivar los ingredientes que aún faltan en `ingredientes.faltantes`.
> Cubre: structured-JSON

#### Escenario: Ingredientes en casa capturados
- **CUANDO** el usuario dice que ya tiene pasta y tomate
- **ENTONCES** la pasta y el tomate se añaden a `ingredientes.en_casa`, y los ingredientes que requiere el plato pero que no están disponibles se colocan en `ingredientes.faltantes`

#### Escenario: Usuario inseguro de su inventario
- **CUANDO** el usuario dice "no se si tengo todo"
- **ENTONCES** solo los artículos confirmados de forma explícita pasan a `ingredientes.en_casa`, los artículos no confirmados no se dan por presentes y los ingredientes inciertos se tratan como potencialmente `faltantes`

### Requisito: Finalizar los Ingredientes Confirmados
El sistema DEBE calcular `ingredientes.confirmados_finales` antes de la checklist de handoff como `ingredientes.en_casa` más cualquier `mercado.comprado` / `mercado.sustituciones` cuando se haya producido una visita al mercado, de modo que la puerta de handoff (que depende de los ingredientes finales confirmados) sea satisfacible tanto en la ruta sin mercado como tras la compra.
> Cubre: F3, design

#### Escenario: Se tiene todo en casa, sin visita al mercado
- **CUANDO** el usuario ya tiene todos los ingredientes requeridos (`ingredientes.faltantes` está vacío y `mercado.necesita_ir` es `false`)
- **ENTONCES** `ingredientes.confirmados_finales` se rellena a partir de `ingredientes.en_casa` para que el handoff pueda confirmar los ingredientes finales sin una visita al mercado

#### Escenario: Tras una visita al mercado, los finales incluyen compras y sustituciones
- **CUANDO** se ha producido una visita al mercado y el usuario ha comprado artículos y aceptado sustituciones
- **ENTONCES** `ingredientes.confirmados_finales` refleja `ingredientes.en_casa` más `mercado.comprado` y las `mercado.sustituciones` elegidas

### Requisito: Generar el Estado JSON Vivo Inicial
El sistema DEBE ensamblar la intención recopilada, el contexto del servicio, el perfil del usuario, el inventario de la cocina y los ingredientes en el estado JSON vivo canónico, inicializado con `plan_actual.version = 1`, `fase_actual = pre_cocina` y los selectores de runtime configurados para pre-cocina.
> Cubre: T4, structured-JSON

#### Escenario: Estado inicial materializado
- **CUANDO** los nodos de planificación han rellenado plato, personas, nivel/rol, equipamiento e ingredientes
- **ENTONCES** el JSON vivo refleja esos valores con `plan_actual.version = 1`, `fase_actual = pre_cocina`, `runtime.modo_operacion = pre_cocina` y `runtime.modelo_actual = small_fast`

#### Escenario: JSON del extractor mal formado
- **CUANDO** el paso de extracción del LLM devuelve un JSON inválido o parcial
- **ENTONCES** el sistema repara/valida la salida (p. ej. reparación de JSON + validación de esquema) y, ante un fallo irrecuperable, deja el estado válido previo sin cambios y vuelve a preguntar en lugar de persistir un estado corrupto

### Requisito: Producir el Plan Provisional
El sistema DEBE producir un plan provisional en `plan_actual` que contenga `plan_actual.receta_nombre`, `plan_actual.complejidad_global`, `plan_actual.estrategia_ejecucion` y una lista ordenada `plan_actual.pasos` cuyos pasos lleven los metadatos del modelo de paso, registrando la creación del plan en `change_log`.
> Cubre: F5, F6, F7, F8, structured-JSON

#### Escenario: Plan provisional generado con metadatos de paso
- **CUANDO** el estado confirmado se pasa a la generación del plan
- **ENTONCES** `plan_actual.pasos` contiene pasos ordenados donde cada paso tiene `paso.id`, `paso.estado = pendiente`, `paso.criticidad`, `paso.check_in_segundos`, `paso.requiere_confirmacion_usuario`, `paso.punto_no_retorno`, `paso.puede_hacerse_en_paralelo`, `paso.requiere`, `paso.riesgos` e `paso.indicadores_exito`, y se añade una entrada de creación (version, fase, cambio, motivo, impacto) a `change_log`

#### Escenario: Los ingredientes faltantes impulsan necesidades provisionales de compra
- **CUANDO** el plato requiere ingredientes que no están presentes en `ingredientes.en_casa`
- **ENTONCES** los ingredientes faltantes se reflejan en `ingredientes.faltantes` y el plan provisional se genera frente a los recursos realmente disponibles, con los pasos críticos marcados mediante `paso.criticidad`, `paso.punto_no_retorno` y `paso.requiere_confirmacion_usuario`

#### Escenario: El plan se adapta a una capacidad limitada
- **CUANDO** `cocina_disponible.capacidades`/`cocina_disponible.limitaciones` indican una capacidad insuficiente para la escala solicitada (p. ej. risotto para 10 con una olla pequeña)
- **ENTONCES** `plan_actual.estrategia_ejecucion` refleja una estrategia factible (p. ej. por lotes/secuencial) y los pasos que no pueden ejecutarse de forma concurrente se marcan como `paso.puede_hacerse_en_paralelo = false`

### Requisito: Patrón de Dos Pasos de Chat y Extracción
El sistema DEBE mantener la generación de la respuesta conversacional separada de la extracción del estado estructurado, de modo que cada turno de planificación produzca una respuesta en lenguaje natural y una actualización del estado JSON mediante prompts distintos.
> Cubre: T4, structured-JSON

#### Escenario: La respuesta conversacional y la extracción están separadas
- **CUANDO** el usuario responde a una pregunta de planificación
- **ENTONCES** un paso genera la respuesta conversacional adaptada a `usuario.nivel_cocina`/`usuario.rol_agente`, y un paso de extracción independiente actualiza únicamente los campos de estado necesarios y devuelve solo JSON

#### Escenario: La extracción no fabrica datos no confirmados
- **CUANDO** la respuesta del usuario es vaga o está fuera de tema
- **ENTONCES** el paso de extracción no modifica ningún campo confirmado que no pueda justificar a partir del mensaje, añade la información crítica faltante a `handoff.bloqueantes`/datos pendientes, y el paso conversacional formula una pregunta de seguimiento

### Requisito: Memoria Conversacional a lo Largo de los Turnos de Pre-Cocina
El sistema DEBE mantener el contexto conversacional a lo largo de los turnos de pre-cocina utilizando las tres capas de memoria — `messages` para el historial reciente, `plan_actual` como verdad operativa y `change_log` para las decisiones estructuradas — sin tratar nunca `messages` como única fuente de verdad.
> Cubre: T4

#### Escenario: Contexto previo reutilizado en un nodo posterior
- **CUANDO** el usuario indicó personas y una restricción varios turnos antes y ahora está respondiendo a una pregunta sobre el equipamiento
- **ENTONCES** el sistema todavía dispone de `servicio.personas` y `servicio.restricciones` del estado y no vuelve a preguntar por hechos ya capturados

#### Escenario: La memoria sobrevive a la presión de la ventana de contexto
- **CUANDO** la ventana reciente de `messages` ya no contiene una decisión anterior
- **ENTONCES** la decisión sigue siendo recuperable a partir de `plan_actual` y `change_log`, y la planificación continúa de forma coherente sin perder información previamente confirmada
