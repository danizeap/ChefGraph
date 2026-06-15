# Contexto del Proyecto

## Nombre del Proyecto

ChefGraph

## Descripción Breve

Un **agente de cocina** conversacional y adaptativo construido con **LangGraph**. ChefGraph no es un
chatbot de recetas: construye, valida y ejecuta un **plan de cocina vivo** —un JSON mutable y
versionado— desde la primera intención del usuario en lenguaje natural ("Quiero risotto para 6, voy
justo de tiempo y no estoy seguro de tener todo") y a lo largo de toda la compra hasta llegar a la
guía en tiempo real mientras el usuario está cocinando de verdad.

El momento clave es el **handoff delantal** ("apron handoff"): antes del delantal,
ChefGraph diseña y valida el plan; después del delantal, guía la ejecución en directo y
rescata los errores.

## Audiencia / Usuarios

- **Principal (evaluación):** el profesor de la asignatura que evalúa el proyecto final. Entrega en grupo.
- **Usuarios del producto:** cocineros caseros que quieren un sous-chef realista que se adapte a su
  cocina real, nivel de habilidad, tiempo, presupuesto y a lo que realmente ocurre en los fogones.

## Problema Central

Los chatbots de recetas te entregan una receta fija y te abandonan cuando la realidad se desvía: no hay horno,
la sartén es demasiado pequeña, en la tienda no queda chorizo, el ajo se quema. ChefGraph **negocia un
plan realista y ejecutable** ("No te voy a vender una receta que te deje tirado: con lo que
tienes, aquí va una versión que sí puedes sacar adelante") y lo **adapta en directo** a medida que cambian las condiciones
durante la planificación, en el mercado o a media cocción.

## Resultado Deseado

Cuando ChefGraph funciona, un usuario puede mantener una única conversación continua desde la intención hasta un
plato terminado, y en cada turno el agente:

- mantiene una única fuente de verdad (el plan JSON vivo) y versiona cada cambio,
- se niega a ser un "pelota" con platos inviables y propone una alternativa ejecutable,
- enruta la conversación con un **LLM** (no con `if`s codificados a mano) basándose en el estado + el mensaje,
- protege la entrada a la cocina activa tras una lista de comprobación de **handoff** explícita, y
- distingue la precocina (plan/diseño) de la cocina activa (ejecución en directo + rescates).

## Primera Versión Útil

El MVP ejecuta el **Caso 1 de principio a fin** del enunciado como una demo guionizada y reproducible:

> El usuario quiere pasta con tomate + chorizo para 2; tiene pasta y tomate; va al mercado; no
> encuentra chorizo; compra panceta; vuelve; dice "delantal puesto"; cocina paso a paso; termina.

Demostrando: JSON inicial → mercado dinámico → sustitución → reevaluación de viabilidad →
snapshot del delantal → cocina activa → siguiente paso → cierre, cumpliendo a la vez todos los requisitos
técnicos obligatorios y los 10 requisitos funcionales fijos.

## Stack y Herramientas

Preferidos:

- **Python 3.11**, **LangGraph** para el grafo, **LangChain** para las llamadas al LLM.
- **Pydantic v2** para el estado tipado y la validación de JSON; `json-repair` para un parseo robusto.
- **python-dotenv** para la configuración; **pytest** para los tests.
- Una **capa LLM agnóstica del proveedor** (`LLM_PROVIDER` = `openai` | `anthropic` | `mock`),
  con OpenAI por defecto para encajar con la Práctica 4, y un **backend mock sin clave** para que el grafo
  siempre se ejecute sin clave/internet.
- La fuente de conocimiento externa (el requisito de RAG) es una **base de conocimiento JSON local**
  bajo `data/` (técnicas, sustituciones, reglas de equipamiento), consultada por helpers de recuperación.

Evitar (anti-requisitos, doc maestro §19):

- RAG vectorial (Qdrant) en la v1, un frontend antes de que el grafo funcione, un único
  prompt gigante que lo haga todo, y flujos de recetas codificados a mano.

## Datos e Integraciones

- `data/techniques.json` — criticidad de la técnica, segundos de comprobación, riesgos, explicaciones adaptadas al nivel.
- `data/substitutions.json` — roles de los ingredientes, esencialidad, candidatos a sustituto, impacto si falta.
- `data/equipment_rules.json` — requisitos de equipamiento por tipo de plato, riesgo de escala, alternativas.
- Proveedor LLM mediante la clave de API que aporta quien ejecuta en el momento de la evaluación (nunca se incluye en el repositorio).

## Restricciones

- **Nunca incluir secretos / claves de API / `.env`.** Quien ejecuta aporta su propia clave.
- **Debe ejecutarse con *o* sin clave de API** (fallback mock) para que la demo nunca falle de forma crítica en la evaluación.
- Plazo académico; entrega en **grupo**.
- La entrega debe ser **totalmente legible como archivos planos** (sin necesidad de ninguna herramienta para evaluarla).

## Preferencias de Diseño / UX

Una conversación de terminal/notebook que se sienta como un chef realista: concreto, no complaciente,
adaptativo al nivel (principiante → paso a paso; avanzado → sous-chef parco), y que imprime el
JSON vivo, el `change_log` y el `cooking_log` para que el flujo sea visible.

## Definición de Terminado

Según el enunciado + el doc maestro §17, el proyecto está terminado cuando: ejecuta una conversación completa
desde la intención hasta el cierre; tiene ≥4 nodos LangGraph y ≥1 arista condicional; tiene **enrutado
inferido por LLM**; mantiene memoria conversacional + estado estructurado; usa una fuente externa JSON/mock;
genera y actualiza JSON estructurado con `change_log` + `cooking_log`; realiza el handoff
del delantal; separa la precocina de la cocina activa; gestiona un mercado dinámico, un plato
no viable y un error a media cocción; y entrega una conversación de prueba completa documentada.

## Preguntas Abiertas

- Cuál de los 5 casos del doc maestro demostrar más allá del Caso 1 (no viable, escala, error a media cocción, silencio).

## Contexto Resuelto

- **Plazo:** ~24 horas desde 2026-06-14 (ajustado → alcance enfocado al MVP, primero la demo real, después el pulido).
- **Autores:** Daniel Paez, Pablo Trigo.
- **Clave de OpenAI:** disponible para pruebas → grabar una conversación de prueba real (no mock) como transcripción entregable.

## Decisiones Duraderas

| Fecha | Decisión | Motivo |
| --- | --- | --- |
| 2026-06-14 | Capa LLM agnóstica del proveedor con un backend `mock` sin clave | La demo debe ejecutarse en la evaluación con o sin clave; cumple el "enrutado LLM real" cuando hay clave presente |
| 2026-06-14 | Base de conocimiento JSON bajo `data/` como fuente de RAG (sin BD vectorial) | Satisface el requisito de "BD/fuente externa mock"; evita la sobreingeniería según los anti-requisitos |
| 2026-06-14 | Construir mediante Desarrollo Guiado por Especificaciones usando **Drydock** (incorporado, en vivo) | Obtiene el bonus de SDD y presenta Drydock al profesor de cuya asignatura de SDD surgió |
| 2026-06-14 | Alcance del MVP = Caso 1 de principio a fin + los otros cuatro casos como escenarios concretos | "Se ejecuta de principio a fin" gana a "28 nodos que no se ejecutan"; el mínimo de la rúbrica son 4 nodos |
