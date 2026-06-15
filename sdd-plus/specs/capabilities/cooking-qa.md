# Capacidad: Consulta General de Cocina

Capability: cooking-qa

ChefGraph como "GPT para cocina": ademas de planificar y guiar un plato concreto, responde preguntas
culinarias libres (informacion, historia, tecnicas, maridajes, sugerencias de platos) en cualquier
fase, usando la base de conocimiento cuando encaja y el conocimiento general del modelo en lo demas.

## Requisitos

### Requisito: Responder consultas culinarias libres
El sistema DEBE responder preguntas o peticiones culinarias generales del usuario (informacion sobre
un plato, sugerencias de recetas, tecnicas, maridajes) sin obligar a volver al flujo de planificacion.
> Cubre: design

#### Escenario: Sugerencia de platos sin plato fijado
- **CUANDO** el usuario pide "dame 5 platos italianos faciles para un principiante" antes de elegir un plato
- **ENTONCES** el router dirige a `consulta_general` y la respuesta ofrece sugerencias utiles, sin forzar la pregunta "¿que quieres cocinar?"

#### Escenario: Consulta a mitad de cocina
- **CUANDO** durante la cocina activa el usuario pregunta algo general ("¿que vino marida con esto?")
- **ENTONCES** el router de cocina activa dirige a `consulta_general`, responde, y el estado de cocina (paso actual, logs) se conserva

### Requisito: Recuperacion de hechos cuando encaja
El sistema DEBE inyectar hechos de la base de conocimiento (tecnicas/sustituciones/equipo) en la
respuesta cuando la pregunta coincide con una entrada, y usar conocimiento general en caso contrario.
> Cubre: T1

#### Escenario: Pregunta sobre una tecnica conocida
- **CUANDO** el usuario pregunta por una tecnica presente en la base de conocimiento (p. ej. "sellar carne")
- **ENTONCES** la respuesta refleja los hechos recuperados (criticidad, riesgos, check-in) ademas del conocimiento general
