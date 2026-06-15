# Caza de bugs adversarial — experiencia conversacional

Ronda de QA adversarial: 6 agentes en paralelo condujeron conversaciones REALES con `gpt-5.5` como
usuarios difíciles (principiante perdido, rompe-fases, platos no viables/escala, caos en cocina,
adversario raro) + una revisión de UI/UX. 22 hallazgos. Veredictos: no hubo cuelgues ni excepciones,
el delantal no salta solo, honesto/no complaciente, robusto y cálido — pero con fallos reales de guía.

## Hallazgos críticos (CORREGIDOS y verificados en vivo)

| # | Hallazgo | Causa raíz | Fix |
| --- | --- | --- | --- |
| 1 | **Bucle infinito** cuando el equipo se describe como utensilios ("sartén y olla") | El extractor lo guardaba en `cocina_disponible.utensilios`, pero el gate (`_faltantes_precocina`, `equipamiento_confirmado`) solo miraba `fuentes_calor`/`electrodomesticos` | El gate ahora acepta `utensilios`; el extractor **infiere `fuentes_calor`** cuando se menciona sartén/olla/fuego |
| 2 | **No toma la iniciativa** con el usuario perdido ("no sé", "tú decides") → repregunta en bucle | El nodo `planificacion` solo pedía el siguiente dato | Detecta indecisión y **propone un plato concreto y avanza** (nodo + `PROMPT_CONVERSACION`) |
| 3 | **Cocina improvisa** e ignora su propio plan (plan: microondas; ejecución: olla) | La guía de cocina no estaba anclada al paso del plan | `_paso_detalle(paso)` ancla la guía al paso concreto ("síguelo, no inventes otra receta") en handoff/acompañamiento/siguiente_paso |
| 4 | **Transiciones fantasma** — anuncia "pasamos a cocina" sin cambiar el estado | El LLM afirmaba cambios de fase futuros | `PROMPT_CONVERSACION`: describe la fase ACTUAL, nunca una futura; no anuncia cambios salvo el delantal real |

## Otros (corregidos)

- Banner de fase se reiniciaba a 1 tras reconectar → el mensaje de reconexión ahora envía `fase`.
- "Estamos en X fase" repetido cada turno (robótico) → se menciona la fase solo en transiciones.
- Hint de modo `demo` ensuciaba la bienvenida → retirado del mensaje de bienvenida.
- Código muerto (`_es_senal_listo`) → eliminado.
- Updates de `mercado` descartados por validación → validadores tolerantes en `Mercado`.

## Deferidos / aceptados (no bloqueantes)

- La fase de COMPRAS sigue dependiendo del enrutado por LLM; mejora con los fixes anteriores pero
  puede no mostrarse si el usuario salta el mercado. Aceptable para v1.
- El paso al delantal puede requerir un turno extra si el plan no se generó aún ese turno
  (arquitectura de un-nodo-por-turno). Mitigado porque el plan ahora se genera antes.
- En modo `mock` (sin clave) las respuestas son planas — es el respaldo sin clave, no la experiencia real.

## Validación

Tras los fixes, re-conducido en vivo con `gpt-5.5`: el principiante perdido recibe propuesta e
iniciativa (no bucle); "tengo sartén y olla" se reconoce (infiere fogón) y avanza a plan. El caso del
delantal "cuando llegue a casa" sigue sin saltar a cocina.
