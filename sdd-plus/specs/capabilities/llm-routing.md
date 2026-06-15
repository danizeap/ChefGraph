# Capacidad: Enrutamiento inferido por LLM

Capability: llm-routing

ChefGraph decide qué nodo del grafo visitar a continuación haciendo que un LLM analice la conversación y el estado de la sesión en vivo, en lugar de ramificar en función de un único campo booleano. Esta capacidad es responsable de los dos enrutadores inferidos por LLM —el enrutador pre-cocina y el enrutador cocina-activa—, sus contratos de entrada, sus vocabularios fijos de `next_node` y el comportamiento robusto de respaldo cuando el LLM devuelve un JSON malformado o un nodo fuera del conjunto permitido.

## Requisitos

### Requisito: El enrutador pre-cocina decide el siguiente nodo mediante LLM
El sistema DEBE, mientras `runtime.modo_operacion` sea `pre_cocina`, decidir el destino de la arista condicional pasando el último mensaje del usuario en `messages` junto con el estado actual de la sesión a un LLM, y DEBE usar el `next_node` devuelto por el LLM como decisión de enrutamiento en lugar de ramificar en función de cualquier campo booleano de estado.
> Cubre: T2, T3

#### Escenario: Ruta inferida hacia el mercado a partir de una respuesta en lenguaje natural
- **CUANDO** el último mensaje del usuario indica que carece de ingredientes y acepta ir al mercado (p. ej. "no tengo chorizo, puedo ir a comprar"), y el estado actual refleja `ingredientes.faltantes` sin cubrir
- **ENTONCES** el enrutador pre-cocina devuelve un objeto JSON cuyo `next_node` es `mercado` con un `reason` no vacío, y el enrutamiento sigue ese valor

#### Escenario: Mensajes distintos pueden producir rutas distintas desde el mismo estado
- **CUANDO** se evalúan dos últimos mensajes de usuario diferentes frente a un estado por lo demás idéntico (uno pidiendo cambiar el plato, otro confirmando que está listo)
- **ENTONCES** el enrutador puede devolver valores de `next_node` distintos (p. ej. `captura_intencion` frente a `confirmacion_final`), lo que confirma que la decisión se infiere del mensaje y del estado, y no de una comprobación booleana fija

### Requisito: Vocabulario de salida del enrutador pre-cocina
El sistema DEBE restringir el `next_node` del enrutador pre-cocina exactamente a los siguientes valores: `captura_intencion`, `contexto_servicio`, `perfil_usuario`, `inventario_cocina`, `ingredientes_casa`, `evaluacion_viabilidad`, `adaptacion_plato`, `plan_provisional`, `mercado`, `confirmacion_final`, `snapshot_delantal`, `handoff`. La salida del enrutador DEBE ser un objeto JSON que contenga las claves `next_node`, `reason` y `updates`.
> Cubre: T2, T3

#### Escenario: Se acepta un nodo válido del vocabulario
- **CUANDO** el enrutador devuelve `{"next_node": "evaluacion_viabilidad", "reason": "...", "updates": {...}}`
- **ENTONCES** el valor se acepta como ruta válida porque `evaluacion_viabilidad` está en el conjunto permitido, y los `updates` contenidos son elegibles para aplicarse al estado

#### Escenario: Un nodo de cocina-activa se rechaza en el contexto pre-cocina
- **CUANDO** el enrutador pre-cocina devuelve un `next_node` como `rescate_culinario`, que pertenece únicamente al vocabulario de cocina-activa
- **ENTONCES** el valor se trata como fuera de vocabulario para este enrutador y se aplica el respaldo de fuera de vocabulario en lugar de enrutar hacia él

### Requisito: El enrutador cocina-activa decide el siguiente nodo mediante LLM
El sistema DEBE, mientras `runtime.modo_operacion` sea `cocina_activa`, decidir el destino de la arista condicional pasando el último mensaje del usuario, el paso activo actual, `estado_cocina.criticidad_paso` y el `cooking_log` relevante a un LLM, y DEBE usar el `next_node` devuelto por el LLM como decisión de enrutamiento.
> Cubre: T2, T3

#### Escenario: Ruta inferida hacia el rescate culinario ante un error reportado
- **CUANDO** el usuario reporta un error de cocción durante la cocina activa (p. ej. "se me quemo el ajo") mientras un paso está en curso
- **ENTONCES** el enrutador cocina-activa devuelve un objeto JSON con `next_node` igual a `rescate_culinario`, un `reason` no vacío y un valor `urgency`, y el enrutamiento sigue ese valor

#### Escenario: La criticidad y el contexto del paso informan la ruta
- **CUANDO** el paso activo tiene `paso.criticidad` de `alta` y el usuario permanece en silencio más allá de la ventana permitida
- **ENTONCES** el enrutador puede devolver `checkin_activo` en lugar de `esperar`, lo que refleja que la decisión de enrutamiento usa la criticidad del paso y el contexto del registro, y no un único campo booleano

### Requisito: Vocabulario de salida del enrutador cocina-activa
El sistema DEBE restringir el `next_node` del enrutador cocina-activa exactamente a los siguientes valores: `explicacion_adaptada`, `siguiente_paso`, `esperar`, `checkin_activo`, `rescate_culinario`, `adaptacion_durante_cocina`, `punto_no_retorno`, `confirmacion_critica`, `cierre`. La salida del enrutador DEBE ser un objeto JSON que contenga las claves `next_node`, `reason`, `urgency` y `updates`.
> Cubre: T2, T3

#### Escenario: Se acepta un nodo válido del vocabulario con urgencia
- **CUANDO** el enrutador devuelve `{"next_node": "punto_no_retorno", "reason": "...", "urgency": "alta", "updates": {...}}`
- **ENTONCES** el valor se acepta como ruta válida porque `punto_no_retorno` está en el conjunto permitido, y `urgency` se transporta junto con la decisión

#### Escenario: Un nodo de pre-cocina se rechaza en el contexto cocina-activa
- **CUANDO** el enrutador cocina-activa devuelve un `next_node` como `mercado`, que pertenece únicamente al vocabulario de pre-cocina
- **ENTONCES** el valor se trata como fuera de vocabulario para este enrutador y se aplica el respaldo de fuera de vocabulario en lugar de enrutar hacia él

### Requisito: Análisis robusto del JSON de salida del enrutador
El sistema DEBE analizar la salida bruta del LLM de cada enrutador mediante un analizador JSON tolerante que se recupere de las malformaciones habituales (texto circundante, vallas de código, comas finales, comillas simples). Si no se puede recuperar un objeto válido, el enrutador NO DEBE provocar el fallo del grafo y DEBE invocar en su lugar la ruta de respaldo determinista.
> Cubre: T2, design

#### Escenario: Se recupera un JSON dentro de una valla de código
- **CUANDO** el LLM devuelve su objeto envuelto en una valla de código markdown o con texto explicativo previo
- **ENTONCES** el analizador tolerante extrae y devuelve el objeto JSON subyacente, y el enrutamiento procede con el `next_node` recuperado

#### Escenario: Una salida irrecuperable activa un respaldo seguro, no un fallo
- **CUANDO** el LLM devuelve texto del que no se puede recuperar ningún objeto JSON válido (p. ej. una cadena vacía o texto puro sin ningún objeto)
- **ENTONCES** el enrutador devuelve una ruta de respaldo determinista (el enrutador pre-cocina permanece en/regresa al nodo pre-cocina actual; el enrutador cocina-activa devuelve `checkin_activo`) y registra el fallo de análisis en lugar de lanzar una excepción no gestionada

### Requisito: Respaldo para next-node fuera de vocabulario
El sistema DEBE validar el `next_node` de cada enrutador frente al vocabulario permitido de ese enrutador, y DEBE reemplazar cualquier valor que no esté en el conjunto por un respaldo determinista dentro del vocabulario, de modo que el enrutamiento apunte siempre a un nodo real del grafo.
> Cubre: T2, T3

#### Escenario: Un nombre de nodo alucinado se reemplaza por un destino seguro
- **CUANDO** un enrutador devuelve un `next_node` que es JSON bien formado pero que no está en el vocabulario permitido (p. ej. `"next_node": "ir_al_super"`)
- **ENTONCES** el valor se rechaza y se reemplaza por el respaldo determinista del enrutador (el enrutador pre-cocina permanece en/regresa al nodo actual; el enrutador cocina-activa devuelve `checkin_activo`), y la sustitución se registra para su diagnóstico

#### Escenario: La falta de la clave next_node recurre a un respaldo seguro
- **CUANDO** el objeto analizado es JSON válido pero omite la clave `next_node`
- **ENTONCES** el enrutador aplica el mismo respaldo dentro del vocabulario en lugar de enrutar a un nodo indefinido

### Requisito: Los updates del enrutador se aplican de forma atómica con la decisión de ruta
El sistema DEBE aplicar el objeto `updates` de un enrutador al estado de la sesión únicamente cuando el enrutador produzca un `next_node` válido dentro del vocabulario; cuando se tome una ruta de respaldo debido a un JSON malformado o a un nodo fuera de vocabulario, el sistema NO DEBE aplicar `updates` parciales o no verificados.
> Cubre: T2, design

#### Escenario: Se aplican los updates ante una decisión válida
- **CUANDO** el enrutador pre-cocina devuelve un `next_node` válido de `mercado` con `updates` de `{"fase_actual": "mercado"}`
- **ENTONCES** `fase_actual` se establece en `mercado` como parte de tomar esa ruta

#### Escenario: Se descartan los updates ante una ruta de respaldo
- **CUANDO** la salida de un enrutador está malformada o lleva un `next_node` fuera de vocabulario pero aún contiene un objeto `updates`
- **ENTONCES** los `updates` no se aplican, se toma la ruta de respaldo determinista, y el estado se deja sin cambios salvo por el diagnóstico de fallo de enrutamiento registrado
