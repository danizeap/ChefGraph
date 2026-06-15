# Brief: chefgraph-mvp

## Objetivo

Implementar el MVP de ChefGraph: un agente de cocina LangGraph ejecutable que diseña, valida y
guía un plan de cocina vivo desde la intención hasta un plato terminado, satisfaciendo todos los
requisitos técnicos obligatorios (T1–T4) y los diez requisitos funcionales fijos (F1–F10), y
demostrándolo con una conversación de prueba grabada y completa.

## Especificaciones autoritativas

Las especificaciones de capacidad vivas en [`sdd-plus/specs/capabilities/`](../../specs/capabilities/)
son la fuente de verdad para este cambio (9 capacidades, 63 requisitos). La cobertura de cada
requisito T#/F# se rastrea en
[`REQUIREMENTS-TRACEABILITY.md`](../../specs/REQUIREMENTS-TRACEABILITY.md); la revisión
adversarial y su resolución están en [`SPEC-REVIEW.md`](../../specs/SPEC-REVIEW.md).

## Dentro del alcance

- El modelo de estado vivo completo + el modelo de pasos (`state-model`).
- Planificación pre-cocina, evaluación de viabilidad, bucle dinámico de mercado, entrega de delantal, cocción activa.
- Dos routers inferidos por LLM + un LangGraph compilado con ≥4 nodos y ≥1 arista condicional.
- Una base de conocimiento JSON local (`data/`) consultada por helpers de recuperación (la fuente RAG).
- Capa LLM agnóstica del proveedor (openai | anthropic | mock) con fallback sin clave.
- Una demo CLI y una conversación de prueba completa grabada (Caso 1), más los otros cuatro casos del documento maestro.

## Fuera del alcance (v1)

- RAG vectorial/de embeddings, un frontend web/móvil, voz, análisis de imágenes, simulación
  real de silencio basada en marcas de tiempo más allá de un simple comando/marcador (anti-requisitos del documento maestro §19).

## Hecho cuando

`sdd.py verify chefgraph-mvp` pasa, los escenarios de prueba pasan, la transcripción grabada muestra el
flujo completo (intención → sustitución de mercado → reevaluación de viabilidad → delantal → cocción activa → cierre),
y el subagente `verifier` confirma el diff, las pruebas y la evidencia.
