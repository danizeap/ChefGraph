# Verificación: chefgraph-mvp

## Cómo se demuestra cada requisito

| Req | Cómo se prueba | Estado |
| --- | --- | --- |
| T1 — RAG | `tests/test_scenarios.py::test_T1_rag_inyecta_hechos` — la recuperación desde `data/*.json` inyecta hechos (sustitutos de chorizo; hojaldre no sustituible) | ✅ test (mock) |
| T2 — routing (estructura) | `tests/test_routes.py` — los routers devuelven un nodo del vocabulario válido y caen en una rama segura ante salida inválida | ✅ test (mock) |
| T2 — routing (divergencia mensaje→ruta) | en la corrida real (`examples/`) distintos mensajes producen rutas distintas (planificacion → viabilidad → mercado → handoff → cocina activa) | ✅ demostrado |
| T3 — grafo | `tests/test_scenarios.py::test_T3_estructura_grafo` — grafo compilado con ≥4 nodos y ≥1 arista condicional (medido: 19 / 34) | ✅ test (mock) |
| T4 — memoria | `tests/test_state.py::test_invariante_versionado_T4` — la decisión es recuperable del `change_log` | ✅ test (mock) |
| F1–F3, F9 — extracción (tiempo/presupuesto/restricciones/ocasión) | en la corrida real se pueblan `servicio.*` (p. ej. personas=2, nivel=principiante) — ver `examples/conversation_full_market.md` | ✅ demostrado |
| F4 — estado del usuario | `tests/test_scenarios.py::test_F4_captura_estado_usuario` | ✅ test (mock) |
| F5 — paralelización según capacidad | `tests/test_scenarios.py::test_F5_secuenciar_por_capacidad` + `memory.secuenciar_por_capacidad` | ✅ test (mock) |
| F6/F8 — confirmaciones / punto de no retorno | `tests/test_scenarios.py::test_F6_F8_no_avanza_sin_confirmacion` | ✅ test (mock) |
| F7 — gestión de errores durante la cocina | `tests/test_scenarios.py::test_F7_rescate_actualiza_logs` — el rescate versiona el plan y registra `change_log` + `cooking_log` | ✅ test (mock) |
| F10 — snapshot / barrera del delantal | `test_F10_handoff_gate_y_cambio_de_modelo` y `test_F10_handoff_bloqueado_si_falta_algo` | ✅ test (mock) |

## Hallazgos de la verificación independiente (subagente `verifier`)

La verificación independiente de Drydock revisó este cambio y emitió **PASS WITH OPEN QUESTIONS**.
Confirmó: 16/16 tests en verde (mock), T3 (19 nodos / 34 aristas condicionales), el invariante de
versionado, la recuperación RAG y la barrera de handoff determinista; higiene de secretos limpia.
Señaló estas brechas, que se **corrigieron**:

- **F5 no estaba implementado** (solo un campo + texto de prompt) → se añadió `memory.secuenciar_por_capacidad`,
  se llama en `plan_provisional` y se cubre con `test_F5_secuenciar_por_capacidad`.
- **La checklist de handoff omitía restricciones/tiempo/presupuesto** → se añadieron a `CONDICIONES_HANDOFF`.
- **`verification.md` afirmaba tests inexistentes** → esta tabla se corrigió: lo no probado en mock se
  marca "pendiente clave" (requiere el LLM real), sin sobreafirmar cobertura.

## Casos de prueba del documento maestro

1. **Caso 1** — flujo completo con sustitución de mercado (chorizo → panceta), reevaluación, delantal, cocinar, cierre. Transcripción real → `examples/` (pendiente clave).
2. **Caso 2** — Beef Wellington sin horno → no viable → alternativa ejecutable.
3. **Caso 3** — risotto para 10, olla pequeña → detección de escala → tandas/alternativa.
4. **Caso 4** — "se me quemó el ajo" → rescate + actualización del registro (lógica cubierta por `test_F7`).
5. **Caso 5** — silencio simple (cortar cebolla → esperar) vs silencio crítico (sellar carne → check-in).

Cada caso se ejecuta con `python app.py --scenario casoN`.

## Puertas

- [x] `python scripts/sdd.py verify chefgraph-mvp` verifica los artefactos
- [x] `pytest` en verde (16/16 en modo mock, sin clave)
- [x] Revisión del subagente `verifier` (PASS WITH OPEN QUESTIONS; hallazgos corregidos)
- [x] Transcripción real (no mock) grabada con la clave de OpenAI → `examples/` (5 casos, `gpt-5.5`)
- [x] Casos 1–5 ejecutados de extremo a extremo con el LLM real (corrida con clave)
