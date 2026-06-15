# Registro de decisiones: chefgraph-mvp

| Fecha | Decisión | Motivo |
| --- | --- | --- |
| 2026-06-14 | Capa de LLM independiente del proveedor (`openai`/`anthropic`/`mock`), con OpenAI por defecto | La demo debe poder ejecutarse con la propia clave del evaluador O sin clave; OpenAI coincide con la Práctica 4 |
| 2026-06-14 | Backend `mock` sin clave con repliegue automático cuando no hay clave | El notebook/CLI nunca debe fallar de forma fatal durante la evaluación; la robustez se evalúa |
| 2026-06-14 | Base de conocimiento en JSON (`data/`) como fuente del RAG, sin base de datos vectorial | Satisface T1 (fuente de BD/mock); evita la sobreingeniería (anti-requisitos §19) |
| 2026-06-14 | `state-model` es la única fuente de verdad para el versionado/registro/invalidación | El crítico señaló riesgo de divergencia al reiterar esto en 4 especificaciones |
| 2026-06-14 | Una capacidad dedicada `graph-structure` se responsabiliza de T3 | El crítico señaló que T3 (≥4 nodos, ≥1 arista condicional) era inverificable/huérfano |
| 2026-06-14 | El MVP = Caso 1 de principio a fin + Casos 2–5 como escenarios; no los 28 nodos de forma literal | "Funciona de principio a fin" prevalece sobre "28 nodos que no funcionan" con un plazo de 24 h |
| 2026-06-14 | Las especificaciones se escriben directamente como especificaciones vivas (no delta y luego sincronización) | Tiempo limitado; las especificaciones vivas son la autoridad y son lo que lee el evaluador |
| 2026-06-14 | Los secretos (`.env`) los crea el Owner, nunca el agente | El hook de secretos de Drydock bloquea los archivos de credenciales creados por el agente (por diseño) |
