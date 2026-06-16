# Capacidad: Enrutamiento Inferido por LLM — Delta (guardas deterministas)

Capability: llm-routing

Delta que ENDURECE el enrutamiento (ideas de YesChef) sin cambiar que el LLM siga decidiendo los casos
ambiguos. Añade overrides deterministas pre-LLM, un guard anti-retroceso y procedencia de la ruta.

## Requisitos

### Requisito: Overrides deterministas pre-LLM (con LLM real)
El sistema DEBE, cuando hay LLM real, resolver por estado las transiciones de pre-cocina inequívocas
(mercado, marcha de planificación) ANTES de llamar al LLM, y hacer bail al LLM ante señales ambiguas
(consulta general o "listo para cocinar"). En modo `mock` NO se aplican (el estado no se rellena).
> Cubre: design, mejora-post-entrega

#### Escenario: Señal de mercado con plan en marcha
- **CUANDO** el usuario dice "no encontré el chorizo" y ya hay faltantes o plan
- **ENTONCES** el router elige `mercado` sin llamar al LLM, con `router_mode="override_mercado"`

#### Escenario: Bail ante consulta general
- **CUANDO** el usuario pregunta algo general ("dame 5 platos italianos")
- **ENTONCES** los overrides NO disparan y decide el LLM (puede ir a `consulta_general`)

### Requisito: Guard anti-retroceso
El sistema DEBE, si el LLM elige volver a capturar datos ya completos (con plan ya hecho y sin info
nueva), reescribir la ruta hacia adelante (confirmación/viabilidad).
> Cubre: design

#### Escenario: El LLM retrocede con plan ya hecho
- **CUANDO** ya hay plan y datos básicos y el LLM elige `planificacion` sin updates
- **ENTONCES** la ruta se reescribe a `confirmacion_final`/`evaluacion_viabilidad` con `router_mode="anti_retroceso"`

### Requisito: Procedencia de la ruta
El sistema DEBE registrar en `runtime` la procedencia de cada decisión de ruta: override, `llm_<modelo>`,
fallback, anti-retroceso o determinista por silencio.
> Cubre: trazabilidad

#### Escenario: Ruta etiquetada
- **CUANDO** se decide cualquier ruta
- **ENTONCES** `runtime.ruta_modo` refleja cómo se tomó (visible en la UI "Ruta & RAG")
