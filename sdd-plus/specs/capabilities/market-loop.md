# Capacidad: Bucle Dinámico de Mercado

Capability: market-loop

Esta capacidad es responsable de la fase de mercado de una sesión de ChefGraph: genera una lista de la compra inteligente (prioridad, rol culinario, sustitutos, impacto si falta, presupuesto), conduce una conversación dinámica de mercado (artículo no encontrado, demasiado caro, se encontró una versión distinta/congelada/pequeña, se quiere gastar menos), aplica sustituciones procedentes de la base de conocimiento de sustituciones, actualiza el plan vivo (ingredientes finales, sustituciones, receta, presupuesto, pasos) junto con el change_log, y reevalúa la viabilidad culinaria tras la compra. No ejecuta el perfilado previo a la cocina ni el acompañamiento durante la cocina activa; devuelve el control a la evaluación de viabilidad cuando el subestado de mercado se finaliza.

## Requisitos

### Requisito: Generación de Lista de la Compra Inteligente
El sistema DEBE construir `mercado.lista_compra` a partir de `ingredientes.faltantes`, de modo que cada línea incluya una prioridad, un rol culinario, candidatos a sustituto, una valoración del impacto si falta y una contribución al presupuesto evaluada frente a `servicio.presupuesto`. Los candidatos a sustituto y los datos de rol/impacto DEBEN proceder de la base de conocimiento de sustituciones (T1), no inventarse.
> Cubre: F2, T1, F3

#### Escenario: Lista construida para ingredientes faltantes con anotación de presupuesto
- **CUANDO** `mercado.necesita_ir` es verdadero e `ingredientes.faltantes` contiene chorizo y tomate mientras `servicio.presupuesto` está definido
- **ENTONCES** `mercado.lista_compra` contiene una entrada por cada ingrediente faltante, cada una con prioridad, rol culinario, una lista de sustitutos consultada en la KB de sustituciones (p. ej. chorizo → panceta/sobrasada), una nota de impacto si falta y una contribución al presupuesto; y `mercado.estado` se fija en `no_iniciado`

#### Escenario: Se excluye un sustituto incompatible con las restricciones
- **CUANDO** un ingrediente faltante tiene sustitutos en la KB pero uno de ellos infringe una entrada de `servicio.restricciones`
- **ENTONCES** ese sustituto se omite de la lista de sustitutos del artículo y se conservan los demás sustitutos procedentes de la KB (si los hay), de modo que ningún sustituto propuesto entra en conflicto con `servicio.restricciones`

#### Escenario: La base de conocimiento no tiene entrada para un ingrediente
- **CUANDO** un ingrediente faltante no figura en la base de conocimiento de sustituciones
- **ENTONCES** la línea de la lista se crea igualmente con prioridad, rol y contribución al presupuesto, su lista de sustitutos queda vacía y su impacto si falta se marca como indeterminado en lugar de fabricar sustitutos

### Requisito: Enrutamiento de la Conversación Dinámica de Mercado
El sistema DEBE interpretar los mensajes de mercado de formato libre del usuario y dirigir cada uno al tratamiento de mercado correcto basándose en un análisis del mensaje y del estado actual mediante LLM (T2), abarcando como mínimo: artículo no encontrado, artículo demasiado caro, artículo alternativo encontrado, solo disponible una versión congelada/pequeña/distinta, y una petición de gastar menos. La decisión NO DEBE ser una ramificación booleana fija de tipo if.
> Cubre: T2, T4, F2

#### Escenario: Un mensaje de no encontrado activa la ruta de sustitución
- **CUANDO** el usuario dice "no encontré chorizo" durante la fase de mercado
- **ENTONCES** el enrutador clasifica el evento como no encontrado, el artículo afectado se registra en `mercado.no_encontrado`, y el flujo avanza hacia la sustitución en lugar de hacia la confirmación de compra

#### Escenario: Una petición de gastar menos activa la ruta de reequilibrio de presupuesto
- **CUANDO** el usuario dice "quiero gastar menos" mientras `mercado.estado` es `en_curso`
- **ENTONCES** el enrutador clasifica el evento como una petición de reducción de presupuesto y dirige al reequilibrio de plan/presupuesto, considerando sustitutos más baratos de la KB para las líneas de la lista de mayor coste

#### Escenario: Mensaje de mercado ambiguo o no relacionado
- **CUANDO** el usuario envía un mensaje durante la fase de mercado que no se asigna claramente a un evento de mercado conocido (p. ej. una pregunta fuera de tema)
- **ENTONCES** el sistema formula una única pregunta aclaratoria, deja `mercado.estado`, `mercado.comprado` y `mercado.no_encontrado` sin cambios, y no aplica ninguna sustitución ni cambio de plan hasta que se resuelve la intención

### Requisito: Continuidad Conversacional Entre Turnos de Mercado
El sistema DEBE mantener el contexto de mercado a lo largo de múltiples turnos usando las tres capas de memoria, de modo que las compras, los artículos no encontrados y las decisiones de sustitución acumuladas antes en la compra sigan siendo autoritativas y no se pierdan cuando llega un nuevo mensaje de mercado. `messages` NO DEBE ser nunca la única fuente de verdad.
> Cubre: T4

#### Escenario: Un turno posterior preserva las compras anteriores
- **CUANDO** el usuario informa de la compra de tomate en un turno y, en un turno posterior, informa de que no encuentra chorizo
- **ENTONCES** `mercado.comprado` sigue conteniendo tomate, `mercado.no_encontrado` contiene ahora chorizo, y ambos se reflejan al calcular `ingredientes.confirmados_finales`

#### Escenario: Reconstruir el estado tras una referencia imprecisa
- **CUANDO** el usuario dice "cámbialo entonces" refiriéndose a un artículo comentado dos turnos antes
- **ENTONCES** el sistema resuelve el referente a partir de `mercado.lista_compra`, `mercado.no_encontrado` y `change_log` en lugar de únicamente del último mensaje, y actúa sobre el artículo correcto

### Requisito: Decisión de Sustitución y Actualización del Plan
El sistema DEBE, cuando un artículo no se encuentra o se rechaza por precio, decidir una sustitución extraída de la base de conocimiento de sustituciones (T1), registrarla en `mercado.sustituciones` y aplicar las consecuencias al plan vivo: actualizar `ingredientes.confirmados_finales`, `plan_actual.receta_nombre` si la identidad del plato cambia, las entradas afectadas en `plan_actual.pasos` y el presupuesto estimado. Todo cambio que afecte al plan DEBE incrementar `plan_actual.version`.
> Cubre: T1, F2, F3

#### Escenario: Chorizo sustituido por panceta actualiza el plan y los ingredientes
- **CUANDO** el chorizo está en `mercado.no_encontrado` y la KB ofrece panceta como sustituto que respeta `servicio.restricciones`
- **ENTONCES** se añade una entrada de sustitución (chorizo → panceta) a `mercado.sustituciones`, la panceta reemplaza al chorizo en `ingredientes.confirmados_finales`, los pasos afectados en `plan_actual.pasos` se actualizan, y `plan_actual.version` se incrementa en uno

#### Escenario: Un ingrediente esencial no sustituible bloquea el plato
- **CUANDO** un artículo marcado como no sustituible / de alta esencialidad en la KB (p. ej. hojaldre para el Beef Wellington) está en `mercado.no_encontrado`
- **ENTONCES** no se aplica ningún sustituto fabricado, se propaga el impacto si falta de la KB, y el flujo aplaza la decisión sobre el plato a la reevaluación de viabilidad en lugar de intercambiar ingredientes en silencio

### Requisito: Seguimiento del Impacto de Mercado en el Presupuesto
El sistema DEBE señalar cuándo los eventos de mercado afectan al presupuesto fijando `mercado.presupuesto_afectado` y DEBE mantener el coste acumulado conciliable frente a `servicio.presupuesto`, de modo que un sobrecoste de presupuesto o un ajuste exitoso de gastar menos sea observable.
> Cubre: F2

#### Escenario: Un artículo demasiado caro activa el indicador de presupuesto afectado
- **CUANDO** el usuario informa de que un artículo es demasiado caro y se adopta un sustituto más barato de la KB
- **ENTONCES** `mercado.presupuesto_afectado` se fija en verdadero y el coste acumulado ajustado refleja el sustituto más barato

#### Escenario: El coste acumulado supera el presupuesto
- **CUANDO** el coste acumulado de `mercado.comprado` más las líneas pendientes de la lista supera `servicio.presupuesto`
- **ENTONCES** `mercado.presupuesto_afectado` es verdadero, el sobrecoste se expone como entrada para la reevaluación de viabilidad, y el sistema no continúa en silencio como si el presupuesto se hubiera cumplido

### Requisito: Registro de Cambios al Producirse Cambios de Mercado
El sistema DEBE añadir una entrada estructurada a `change_log` por cada cambio de mercado que afecte al plan, donde cada entrada contiene version, fase, cambio, motivo e impacto, con `fase` fijada en la fase de mercado.
> Cubre: design

#### Escenario: La sustitución se registra con motivo e impacto
- **CUANDO** el chorizo se sustituye por panceta durante la fase de mercado
- **ENTONCES** se añade una entrada a `change_log` con la `plan_actual.version` actual, `fase` = mercado, un `cambio` que describe el intercambio, un `motivo` (artículo no encontrado, la panceta cubre el rol de grasa/sabor) y un `impacto` (p. ej. salsa menos especiada, ajustar con pimentón)

#### Escenario: La salida de actualización malformada del LLM se rechaza, no se registra
- **CUANDO** la actualización de estado producida por el LLM para un cambio de mercado no es JSON válido u omite campos obligatorios de change_log
- **ENTONCES** el sistema repara o rechaza la actualización, no añade una entrada parcial/corrupta a `change_log`, no incrementa `plan_actual.version`, y expone el fallo en lugar de persistir un estado inconsistente

### Requisito: Reevaluación de Viabilidad Posterior al Mercado
El sistema DEBE, una vez que la interacción de mercado se finaliza, fijar `mercado.estado` en `finalizado` y volver a dirigir a la evaluación de viabilidad culinaria para que `viabilidad.estado`, `viabilidad.motivos`, `viabilidad.riesgos` y `viabilidad.decision` se recalculen frente a los ingredientes, las sustituciones y el presupuesto posteriores al mercado. El bucle de mercado NO DEBE avanzar al handoff por sí mismo.
> Cubre: F2, F3, design

#### Escenario: Una compra exitosa se reevalúa como viable y sale del bucle
- **CUANDO** todos los artículos necesarios se compran o sustituyen dentro del presupuesto y el usuario indica que la compra está hecha
- **ENTONCES** `mercado.estado` pasa a `finalizado` y la viabilidad se reevalúa, produciendo un `viabilidad.estado` de viable o adaptable antes de considerar cualquier disponibilidad para el handoff

#### Escenario: La pérdida de un ingrediente esencial conduce a un veredicto no viable y una propuesta
- **CUANDO** el estado posterior al mercado muestra que un ingrediente esencial no sustituible sigue faltando
- **ENTONCES** la reevaluación de viabilidad arroja `viabilidad.estado` = no_viable con `viabilidad.propuesta` fijada en una alternativa ejecutable, y el flujo no marca el bucle de mercado como completado limpiamente para el handoff
