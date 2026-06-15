# Capacidad: Base de Conocimiento (Fuente RAG)

Capability: knowledge-base-rag

Esta capacidad es la fuente de conocimiento externa que satisface el requisito de RAG: una base de conocimiento local en JSON (`data/techniques.json`, `data/substitutions.json`, `data/equipment_rules.json`) consultada por funciones auxiliares de recuperación mediante coincidencia por palabra clave/aproximada (fuzzy) en lugar de una búsqueda por clave exacta de configuración. Es responsable de cargar esas fuentes, devolver los hechos culinarios que mejor coincidan (criticidad de la técnica, roles de sustitución de ingredientes, reglas de escala del equipamiento) e inyectar esos hechos recuperados en los prompts que impulsan el razonamiento de viabilidad, mercado, planificación y cocina activa.

## Requisitos

### Requisito: Base de Conocimiento Local en JSON como Fuente RAG Externa
El sistema DEBE cargar tres fuentes de conocimiento locales en JSON — técnicas, sustituciones y reglas de equipamiento — al arrancar y exponerlas a través de funciones auxiliares de recuperación, de modo que los hechos culinarios procedan de una fuente externa en lugar de estar codificados de forma fija en los prompts o en los pesos del modelo.
> Cubre: T1

#### Escenario: Las fuentes de conocimiento se cargan correctamente
- **CUANDO** la aplicación arranca y el directorio `data/` contiene `techniques.json`, `substitutions.json` y `equipment_rules.json`
- **ENTONCES** cada fuente se analiza para convertirse en registros consultables en memoria y las funciones auxiliares de recuperación informan de que están listas, de modo que los nodos posteriores pueden fundamentar su razonamiento en conocimiento externo

#### Escenario: Una fuente de conocimiento falta o está mal formada
- **CUANDO** un fichero de conocimiento está ausente o contiene JSON no válido en el momento de la carga
- **ENTONCES** el cargador muestra un error claro que identifica el fichero problemático, trata esa fuente como vacía y las funciones auxiliares de recuperación devuelven resultados sin coincidencia para ella en lugar de hacer que la sesión falle

### Requisito: Recuperación por Palabra Clave y Aproximada de Entradas de Conocimiento
El sistema DEBE recuperar las entradas de conocimiento mediante coincidencia por palabra clave/aproximada (fuzzy) frente al término de consulta (nombre de la técnica, nombre del ingrediente o tipo de plato) en lugar de mediante una búsqueda en diccionario por clave exacta, devolviendo la entrada coincidente más próxima y sin lanzar nunca un error de clave para un término desconocido.
> Cubre: T1

#### Escenario: Un término de consulta aproximado coincide con una entrada
- **CUANDO** un nodo consulta la base de conocimiento con un término que no coincide exactamente con la cadena de una entrada (p. ej. "sellar la carne" frente a la entrada "sellar carne", o "lasaña" frente a "lasana")
- **ENTONCES** la función auxiliar de recuperación devuelve la entrada coincidente más próxima por similitud aproximada/por palabra clave

#### Escenario: El término de consulta no tiene ninguna coincidencia aceptable
- **CUANDO** un término de consulta no tiene ninguna entrada por encima del umbral de coincidencia (p. ej. una técnica o un ingrediente desconocidos)
- **ENTONCES** la función auxiliar devuelve un resultado explícito de vacío/sin coincidencia en lugar de lanzar una excepción, y el nodo que la invoca continúa con el razonamiento general propio del LLM en lugar de con hechos inyectados

### Requisito: Inyección de Conocimiento de Técnicas en Pasos y Explicaciones
El sistema DEBE recuperar hechos de técnicas (`criticidad`, `check_in_segundos`, `riesgos` y la explicación adaptada al nivel) de `techniques.json` y ponerlos a disposición para rellenar los metadatos del paso y adaptar la profundidad de la explicación al nivel de cocina del usuario.
> Cubre: T1, F7, F8, F4

#### Escenario: Los hechos de la técnica rellenan la criticidad y el check-in del paso
- **CUANDO** un nodo de planificación o de cocina activa recupera una entrada de técnica para un paso (p. ej. "sellar carne")
- **ENTONCES** la `criticidad` y el `check_in_segundos` recuperados están disponibles para fijar `paso.criticidad`, `paso.check_in_segundos` y `paso.riesgos`, y la ventana de silencio del paso `estado_cocina.silencio_permitido_segundos` puede derivarse del valor de check-in de la técnica

#### Escenario: La profundidad de la explicación se adapta al nivel del usuario
- **CUANDO** el `usuario.nivel_cocina` del usuario es `principiante` y se explica una técnica
- **ENTONCES** la función auxiliar de recuperación proporciona la explicación orientada a principiantes (`explicacion_principiante`); y **CUANDO** `usuario.nivel_cocina` es `avanzado`, se proporciona en su lugar la explicación avanzada (`explicacion_avanzado`)

#### Escenario: La técnica no se encuentra en la base de conocimiento
- **CUANDO** un paso hace referencia a una técnica sin ninguna entrada coincidente en `techniques.json`
- **ENTONCES** no se inyecta ningún hecho de técnica, `paso.criticidad` y `paso.check_in_segundos` recurren a valores por defecto seguros, y la ausencia no se trata como un fallo del flujo de cocina

### Requisito: Conocimiento de Sustituciones para Decisiones de Mercado y Viabilidad
El sistema DEBE recuperar hechos de sustitución (`rol`, `esencialidad`, candidatos de sustitución e `impacto_si_falta`) de `substitutions.json` para los ingredientes, de modo que las fases de mercado y viabilidad puedan construir la lista de la compra inteligente y decidir sustituciones cuando falten artículos.
> Cubre: T1, F2, F3

#### Escenario: Un ingrediente faltante produce candidatos de sustitución
- **CUANDO** un ingrediente aparece en `mercado.no_encontrado` (p. ej. "chorizo") y tiene una entrada de sustituciones
- **ENTONCES** el rol, la esencialidad y los candidatos de sustitución recuperados están disponibles para rellenar `mercado.lista_compra` (prioridad, rol, impacto-si-falta) e impulsar `mercado.sustituciones`

#### Escenario: Falta un ingrediente esencial no sustituible
- **CUANDO** un ingrediente marcado como esencial y no sustituible (p. ej. "hojaldre" con `sustituible: false`) no se puede encontrar
- **ENTONCES** se muestra el `impacto_si_falta` recuperado para que el sistema proponga un plato alternativo mediante `viabilidad.propuesta` en lugar de cambiar el ingrediente de forma silenciosa

### Requisito: Reglas de Equipamiento para Comprobaciones de Escala y Viabilidad
El sistema DEBE recuperar reglas de equipamiento (`requerimientos`, `riesgo_escala`, `alternativas`) de `equipment_rules.json` indexadas por tipo de plato, de modo que la evaluación de viabilidad pueda juzgar si la cocina puede ejecutar el plato a la escala solicitada y ofrecer alternativas cuando no pueda.
> Cubre: T1, F5

#### Escenario: La escala excede la capacidad de la cocina
- **CUANDO** se evalúa la viabilidad de un plato (p. ej. "lasana") cuya regla de equipamiento señala riesgo de escala y `servicio.personas` y `cocina_disponible.capacidades` cumplen esa condición de riesgo
- **ENTONCES** los requerimientos y el motivo de riesgo de escala recuperados alimentan `viabilidad.riesgos` y `viabilidad.motivos`, el veredicto puede pasar a ser `adaptable` o `no_viable`, y las `alternativas` de la regla se ofrecen mediante `viabilidad.propuesta`

#### Escenario: El tipo de plato no tiene regla de equipamiento
- **CUANDO** el tipo de plato solicitado no tiene ninguna entrada coincidente en `equipment_rules.json`
- **ENTONCES** no se afirma riesgo de escala basado en equipamiento a partir de la base de conocimiento, la viabilidad continúa con las señales restantes (`cocina_disponible.*`, `servicio.personas`), y la regla faltante no bloquea la evaluación

### Requisito: Hechos Recuperados Inyectados en los Prompts del LLM como Fundamentación
El sistema DEBE inyectar los hechos devueltos por la recuperación en los prompts pertinentes (viabilidad, planificación, mercado, respuesta conversacional) como contexto de fundamentación, de modo que el LLM razone sobre conocimiento externo en lugar de inventar hechos culinarios.
> Cubre: T1

#### Escenario: Los hechos recuperados fundamentan un prompt
- **CUANDO** un nodo a punto de invocar al LLM ha recuperado hechos de técnica, sustitución o equipamiento para el plato/ingrediente/paso actual
- **ENTONCES** esos hechos se incrustan en el contexto del prompt antes de la invocación, de modo que la salida del modelo queda fundamentada en la base de conocimiento

#### Escenario: No se recuperan hechos para el prompt
- **CUANDO** la recuperación no devuelve hechos coincidentes para ninguna fuente relevante para el nodo actual
- **ENTONCES** el prompt se construye sin conocimiento inyectado, el nodo se ejecuta igualmente, y la respuesta no fabrica afirmaciones de criticidad, sustitutos o equipamiento como si procedieran de la base de conocimiento
