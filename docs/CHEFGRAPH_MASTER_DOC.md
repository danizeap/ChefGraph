# ChefGraph v1.2 - Master Doc para Codex

## Instruccion principal para Codex

Construye un prototipo funcional de **ChefGraph**, un agente conversacional de cocina adaptativo implementado con **LangGraph**. El objetivo no es crear un chatbot de recetas, sino un agente que construye, valida y ejecuta un **plan culinario vivo** desde la intencion inicial del usuario hasta el acompanamiento durante la cocina activa.

El sistema debe cumplir los requisitos del trabajo final: agente conversacional con LangGraph, minimo 4 nodos, al menos una arista condicional, memoria conversacional, routing inferido por LLM y una fuente externa tipo RAG/API/base de datos mock. Para este proyecto, la fuente externa recomendada es una base de conocimiento local en JSON/SQLite con tecnicas, sustituciones, criticidad de pasos, equipamiento y reglas culinarias.

Adjuntar tambien el grafo visual v1.2 como referencia: `chefgraph_v1_2_flowchart.png`.

---

## 1. Vision del producto

**ChefGraph** es un agente conversacional adaptativo de cocina en tiempo real.

El usuario puede empezar con una frase natural como:

> Quiero hacer risotto para 6 personas, tengo poco tiempo y no se si tengo todo.

ChefGraph debe conversar para descubrir:

- que quiere cocinar,
- para cuantas personas,
- cuanto sabe cocinar,
- que equipamiento tiene,
- que ingredientes tiene en casa,
- si tiene que ir al mercado,
- que presupuesto, tiempo y restricciones existen,
- si el plato es viable o necesita adaptacion,
- y cuando el usuario esta realmente listo para cocinar.

El momento clave del producto es el **handoff delantal**:

> Antes del delantal, ChefGraph disena y valida el plan. Despues del delantal, ChefGraph acompana la ejecucion en tiempo real.

---

## 2. Principio central

ChefGraph no genera una receta fija. Mantiene un **JSON vivo, mutable y versionado**.

El plan puede cambiar en cualquier fase:

- en planificacion, por preferencias, nivel, personas, tiempo o equipamiento;
- en mercado, por disponibilidad, precio, presupuesto o sustituciones;
- en cocina activa, por errores, sobrecoccion, falta de utensilios, textura real o incidentes.

Cada cambio debe actualizar:

1. `plan_actual`,
2. `change_log`,
3. `cooking_log` si ocurre durante cocina activa,
4. `handoff.ready_to_cook` si el cambio invalida el plan.

---

## 3. Fases del sistema

ChefGraph tiene cuatro grandes fases:

```text
FASE 1 - PRE-COCINA
Deseo culinario -> contexto de servicio -> perfil usuario -> cocina disponible -> ingredientes -> JSON inicial -> viabilidad -> plan provisional

FASE 2 - MERCADO
Lista inteligente -> conversacion dinamica en mercado -> actualizacion de plan -> reevaluacion de viabilidad

FASE 3 - CIERRE PRE-COCINA
Confirmacion final -> snapshot delantal -> handoff a cocina activa

FASE 4 - COCINA ACTIVA
Cambio de modelo -> acompanamiento paso a paso -> memoria/log -> router cocina activa -> dudas, pasos, silencios, errores, rescates, cierre
```

---

## 4. Grafo v1.2

### Fase 1: Pre-cocina

```text
START
  ↓
NODO 1 - Captura de intencion culinaria
  Pregunta: ¿Que quieres cocinar?
  ↓
NODO 2 - Contexto de servicio
  Pregunta: ¿Para cuantas personas es?
  Extrae: ocasion, tiempo disponible, presupuesto, restricciones, preferencias.
  ↓
NODO 3 - Perfilado del usuario
  Pregunta: ¿Que tanto sabes cocinar?
  Decide rol del agente: chef principal, guia o sous-chef.
  ↓
NODO 4 - Inventario de cocina
  Pregunta segun plato: hornillas, horno, air fryer, microondas, tamano de ollas, sartenes, bandejas, utensilios clave.
  ↓
NODO 5 - Ingredientes en casa
  Pregunta: ¿Que tienes ya?
  ↓
NODO 6 - Generacion de JSON inicial
  Estructura plato, personas, nivel, equipamiento, ingredientes, tiempo, presupuesto, restricciones.
  ↓
NODO 7 - Evaluacion de viabilidad culinaria
  Decide: viable tal cual, viable con adaptacion, no viable/proponer alternativa.
  ↓
NODO 8 - Plan provisional
  Genera receta provisional, ingredientes necesarios, equipamiento, estrategia, riesgos y lista de mercado.
  ↓
NODO 9 - Router pre-cocina
      ├── tengo todo en casa -> NODO 13
      ├── necesito mercado -> NODO 10
      ├── plato no viable -> NODO 8A
      ├── falta equipo clave -> NODO 8A
      ├── falta dato importante -> vuelve al nodo correspondiente
      └── cambiar plato/preferencia -> NODO 1 o NODO 8
```

### Rama de adaptacion

```text
NODO 8A - Adaptacion o rediseno del plato
  Casos:
  - Beef Wellington sin horno -> alternativa ejecutable
  - lasana para 10 en air fryer pequena -> version por tandas o plato alternativo
  - risotto para 10 con olla pequena -> tandas, cambio de plato o estrategia distinta
  - usuario principiante con plato avanzado -> version simplificada
  ↓
  vuelve a NODO 7 - Evaluacion de viabilidad
```

### Fase 2: Mercado

```text
NODO 10 - Lista de mercado inteligente
  Genera lista con prioridad, rol culinario, sustitutos, impacto si falta y presupuesto.
  ↓
NODO 11 - Conversacion dinamica en mercado
  Usuario puede decir:
  - no encontre X
  - esto esta caro
  - encontre Y
  - solo hay version congelada/pequena/distinta
  - quiero gastar menos
  ↓
NODO 12 - Actualizacion del plan por mercado
  Actualiza ingredientes finales, sustituciones, receta, presupuesto, pasos y change_log.
  ↓
  vuelve a NODO 7 - Evaluacion de viabilidad
```

### Fase 3: Cierre pre-cocina y delantal

```text
NODO 13 - Confirmacion final pre-delantal
  Verifica:
  - plato o alternativa confirmada
  - personas confirmadas
  - nivel usuario confirmado
  - equipamiento confirmado
  - ingredientes finales confirmados
  - restricciones confirmadas
  - tiempo/presupuesto considerados
  - receta viable
  - plan generado
  ↓
NODO 14 - Snapshot delantal
  Genera resumen estructurado final.
  ↓
NODO 15 - Handoff a cocina activa
      ├── usuario no listo -> espera / vuelve a pre-cocina
      └── usuario dice “delantal puesto” / “estoy listo” -> cocina activa
```

### Fase 4: Cocina activa

```text
NODO 16 - Cambio de modelo
  Pre-cocina: modelo pequeno/rapido.
  Cocina activa: modelo fuerte.
  ↓
NODO 17 - Acompanamiento paso a paso
  Usa plan actual, nivel usuario, paso activo, criticidad, tiempo esperado, estres/manos ocupadas.
  ↓
NODO 18 - Actualizar memoria y log
  Actualiza paso actual, pasos completados, decisiones, incidentes, cambios de plan, resumen acumulado.
  ↓
NODO 19 - Router cocina activa
      ├── duda tecnica -> NODO 20
      ├── paso completado -> NODO 21
      ├── silencio en paso simple -> NODO 22
      ├── silencio en paso critico -> NODO 23
      ├── error/accidente culinario -> NODO 24
      ├── falta ingrediente durante cocina -> NODO 25
      ├── punto de no retorno -> NODO 26
      ├── confirmacion critica requerida -> NODO 27
      └── plato terminado -> NODO 28
```

### Ramas de cocina activa

```text
NODO 20 - Explicacion adaptada
  Explica segun nivel: principiante, intermedio o avanzado.
  Vuelve a NODO 17.

NODO 21 - Siguiente paso
  Marca paso anterior como completado y carga siguiente paso.
  Vuelve a NODO 17.

NODO 22 - Esperar
  Para pasos de baja atencion: cortar verduras, hervir agua, reposar masa.
  Vuelve a NODO 18.

NODO 23 - Check-in activo
  Para pasos criticos: sellar carne, freir, caramelo, mariscos, punto de coccion.
  Pregunta estado y vuelve a NODO 17.

NODO 24 - Rescate culinario
  Casos: salsa aguada, ajo quemado, pasta pasada, carne cruda, falta tiempo.
  Actualiza plan y vuelve a NODO 17.

NODO 25 - Adaptacion durante cocina
  Cambia ingrediente, tecnica u orden de pasos.
  Actualiza plan y vuelve a NODO 17.

NODO 26 - Punto de no retorno
  Antes de pasos comprometidos: horno, liquido total, cortar pieza cara, mezclar irreversible.
  Pide confirmacion y pasa a NODO 27.

NODO 27 - Confirmacion critica
  No avanza sin respuesta explicita del usuario.
  Vuelve a NODO 17.

NODO 28 - Cierre
  Resume plato terminado, cambios realizados, consejos finales y mejoras para la proxima vez.
  END.
```

---

## 5. Estado central: JSON vivo

Implementar como `TypedDict`, `Pydantic BaseModel` o dataclass compatible con LangGraph.

```json
{
  "fase_actual": "pre_cocina",
  "runtime": {
    "modelo_actual": "small_fast",
    "modo_operacion": "pre_cocina"
  },
  "usuario": {
    "nivel_cocina": null,
    "rol_agente": null,
    "detalle_explicacion": null,
    "estado_actual": {
      "estres": null,
      "manos_ocupadas": false,
      "prefiere_respuestas_cortas": false
    }
  },
  "servicio": {
    "plato_deseado": null,
    "personas": null,
    "ocasion": null,
    "tiempo_disponible_min": null,
    "presupuesto": null,
    "restricciones": [],
    "preferencias": []
  },
  "cocina_disponible": {
    "fuentes_calor": [],
    "electrodomesticos": [],
    "utensilios": [],
    "capacidades": [],
    "limitaciones": []
  },
  "ingredientes": {
    "en_casa": [],
    "faltantes": [],
    "confirmados_finales": []
  },
  "mercado": {
    "necesita_ir": false,
    "estado": "no_iniciado",
    "lista_compra": [],
    "comprado": [],
    "no_encontrado": [],
    "sustituciones": [],
    "presupuesto_afectado": false
  },
  "viabilidad": {
    "estado": null,
    "motivos": [],
    "riesgos": [],
    "decision": null,
    "propuesta": null
  },
  "plan_actual": {
    "version": 1,
    "receta_nombre": null,
    "complejidad_global": null,
    "estrategia_ejecucion": null,
    "pasos": []
  },
  "estado_cocina": {
    "paso_actual_id": null,
    "pasos_completados": [],
    "pasos_pendientes": [],
    "criticidad_paso": null,
    "silencio_permitido_segundos": null,
    "ultima_interaccion": null
  },
  "handoff": {
    "ready_to_cook": false,
    "bloqueantes": [],
    "snapshot_delantal": null
  },
  "change_log": [],
  "cooking_log": [],
  "messages": []
}
```

---

## 6. Modelo de paso de cocina

Cada paso del plan debe tener suficiente metadata para gestionar silencios, criticidad y adaptacion.

```json
{
  "id": 1,
  "nombre": "Saltear camarones",
  "descripcion": "Saltear los camarones a fuego alto hasta que esten rosados y jugosos.",
  "estado": "pendiente",
  "complejidad": "media",
  "tiempo_estimado_min": 3,
  "atencion": "alta",
  "criticidad": "alta",
  "check_in_segundos": 60,
  "requiere_intervencion_activa": true,
  "requiere_confirmacion_usuario": true,
  "punto_no_retorno": false,
  "requiere": {
    "fuente_calor": "hornilla",
    "utensilios": ["sarten"]
  },
  "puede_hacerse_en_paralelo": false,
  "riesgos": ["sobrecoccion", "sarten poco caliente", "textura gomosa"],
  "indicadores_exito": ["color rosado", "textura firme pero jugosa"]
}
```

---

## 7. Base de conocimiento mock

Crear una carpeta `data/` con JSONs simples. No hace falta RAG vectorial en v1; basta una base externa local consultable por funciones. Esto cumple la idea de fuente externa/API/base de datos mock.

### `data/techniques.json`

```json
[
  {
    "tecnica": "sellar carne",
    "criticidad": "alta",
    "check_in_segundos": 90,
    "riesgos": ["quemado", "sarten fria", "sobrecoccion"],
    "explicacion_principiante": "Dorar la carne por fuera en una sarten bien caliente sin moverla demasiado.",
    "explicacion_avanzado": "Sellado fuerte con minima manipulacion y control de temperatura."
  },
  {
    "tecnica": "hervir pasta",
    "criticidad": "baja",
    "check_in_segundos": 300,
    "riesgos": ["pasta pasada", "poca sal", "olla pequena"],
    "explicacion_principiante": "Cocer la pasta en agua hirviendo con sal hasta que este al dente.",
    "explicacion_avanzado": "Coccion al dente en agua salada, reservar agua de coccion."
  }
]
```

### `data/substitutions.json`

```json
[
  {
    "ingrediente": "chorizo",
    "rol": "grasa/sabor especiado",
    "esencialidad": "media",
    "sustitutos": ["panceta", "sobrasada", "setas salteadas", "pimenton + aceite"]
  },
  {
    "ingrediente": "hojaldre",
    "rol": "estructura principal",
    "esencialidad": "alta",
    "sustituible": false,
    "impacto_si_falta": "No se puede hacer Beef Wellington clasico; proponer alternativa."
  }
]
```

### `data/equipment_rules.json`

```json
[
  {
    "plato_tipo": "lasana",
    "requerimientos": ["horno o air fryer con capacidad suficiente", "bandeja"],
    "riesgo_escala": "alto si personas > 6 y equipo pequeno",
    "alternativas": ["pasta gratinada", "lasana por tandas", "boloñesa con pasta"]
  },
  {
    "plato_tipo": "risotto",
    "requerimientos": ["olla o sarten amplia", "fuente de calor estable"],
    "riesgo_escala": "alto si personas >= 8 y olla pequena",
    "alternativas": ["arroz meloso por tandas", "pasta cremosa", "risotto simplificado"]
  }
]
```

---

## 8. Routing inferido por LLM

Debe haber al menos dos routers inferidos por LLM.

### Router pre-cocina

Input: ultimo mensaje del usuario + estado actual.

Output JSON:

```json
{
  "next_node": "mercado",
  "reason": "El usuario no tiene todos los ingredientes y acepto ir al mercado.",
  "updates": {
    "fase_actual": "mercado"
  }
}
```

Valores posibles:

```text
captura_intencion
contexto_servicio
perfil_usuario
inventario_cocina
ingredientes_casa
evaluacion_viabilidad
adaptacion_plato
plan_provisional
mercado
confirmacion_final
snapshot_delantal
handoff
```

### Router cocina activa

Input: ultimo mensaje + paso actual + criticidad + log.

Output JSON:

```json
{
  "next_node": "rescate_culinario",
  "reason": "El usuario reporta ajo quemado durante preparacion de salsa.",
  "urgency": "alta",
  "updates": {
    "estado_cocina.criticidad_paso": "alta"
  }
}
```

Valores posibles:

```text
explicacion_adaptada
siguiente_paso
esperar
checkin_activo
rescate_culinario
adaptacion_durante_cocina
punto_no_retorno
confirmacion_critica
cierre
```

---

## 9. Prompts base

### Prompt extractor/actualizador de estado

```text
Eres el modulo de memoria estructurada de ChefGraph.
Dado el estado JSON actual, el ultimo mensaje del usuario y el plan actual, actualiza solo los campos necesarios.
No inventes datos no confirmados.
Si falta informacion critica, anadela a handoff.bloqueantes o datos_pendientes.
Devuelve exclusivamente JSON valido.
```

### Prompt de viabilidad culinaria

```text
Eres ChefGraph evaluando si un plato es ejecutable en la cocina real del usuario.
Evalua plato deseado, personas, nivel de cocina, tiempo, presupuesto, equipamiento, ingredientes y restricciones.
Decide uno de estos estados: viable, adaptable, no_viable.
No seas complaciente: si el plato no es realista, propone una alternativa que conserve el espiritu del plato.
Devuelve JSON valido con estado, motivos, riesgos, decision y propuesta.
```

### Prompt de plan provisional

```text
Genera un plan culinario estructurado a partir del estado confirmado.
Cada paso debe incluir: id, nombre, descripcion, complejidad, tiempo_estimado_min, atencion, criticidad, check_in_segundos, requiere_intervencion_activa, requiere_confirmacion_usuario, punto_no_retorno, recursos requeridos, riesgos e indicadores_exito.
Adapta el plan al nivel del usuario y al equipamiento disponible.
Devuelve exclusivamente JSON valido.
```

### Prompt de respuesta conversacional

```text
Eres ChefGraph, un agente culinario adaptativo.
Responde de forma natural, concreta y accionable.
Adapta el lenguaje al nivel del usuario:
- principiante: explica paso a paso y evita tecnicismos no explicados.
- intermedio: usa terminos comunes y confirma puntos criticos.
- avanzado: actua como sous-chef, breve y tecnico.
En cocina activa, prioriza instrucciones cortas si el usuario esta estresado o con manos ocupadas.
```

---

## 10. Cambio de modelo

Implementar una abstraccion simple:

```python
PRE_COOKING_MODEL = "small_fast"
ACTIVE_COOKING_MODEL = "strong_realtime"
```

En el prototipo, ambos pueden mapear al mismo modelo real si se quiere ahorrar tiempo, pero el estado debe reflejar el cambio conceptual:

```json
{
  "runtime": {
    "modelo_actual": "strong_realtime",
    "modo_operacion": "cocina_activa"
  }
}
```

El cambio ocurre en `NODO 16 - Cambio de modelo`, despues de `handoff.ready_to_cook == true`.

---

## 11. Memoria y ventana de contexto

No depender solo de `messages`. Mantener tres capas:

1. `messages`: historial reciente para LangGraph.
2. `plan_actual`: verdad operativa actual.
3. `change_log` y `cooking_log`: resumen estructurado de decisiones, cambios e incidentes.

Ejemplo de evento en `change_log`:

```json
{
  "version": 3,
  "fase": "mercado",
  "cambio": "Chorizo sustituido por panceta.",
  "motivo": "El usuario no encontro chorizo y la panceta cubre el rol de grasa/sabor.",
  "impacto": "La salsa sera menos especiada; ajustar con pimenton si hay."
}
```

Ejemplo de evento en `cooking_log`:

```json
{
  "turno": 8,
  "evento": "paso_completado",
  "detalle": "El usuario confirmo que termino la mise en place.",
  "paso_id": 1,
  "resultado": "Pasar a saltear camarones."
}
```

---

## 12. Condiciones del handoff delantal

No permitir cocina activa hasta que se cumpla:

```json
{
  "handoff": {
    "ready_to_cook": true,
    "condiciones_cumplidas": [
      "plato_o_alternativa_confirmada",
      "personas_confirmadas",
      "nivel_usuario_confirmado",
      "equipamiento_confirmado",
      "ingredientes_finales_confirmados",
      "restricciones_confirmadas",
      "tiempo_presupuesto_considerados",
      "receta_viable",
      "plan_generado",
      "usuario_listo"
    ]
  }
}
```

Si falta algo:

```json
{
  "handoff": {
    "ready_to_cook": false,
    "bloqueantes": [
      "equipamiento_clave_no_confirmado",
      "ingredientes_finales_no_confirmados",
      "viabilidad_no_evaluada"
    ]
  }
}
```

---

## 13. Requisitos funcionales fijos

Estos puntos son obligatorios en la logica del proyecto:

1. Tiempo disponible.
2. Presupuesto.
3. Restricciones alimentarias y preferencias.
4. Estado del usuario mientras cocina.
5. Paralelizacion segun capacidad.
6. Puntos de no retorno.
7. Gestion de errores durante cocina.
8. Confirmaciones obligatorias en pasos criticos.
9. Estilo de servicio.
10. Snapshot antes del delantal.

---

## 14. Casos de prueba obligatorios

### Caso 1 - Flujo completo con mercado

Usuario quiere pasta con tomate y chorizo para 2, tiene pasta y tomate, va al mercado, no encuentra chorizo, compra panceta, vuelve, dice delantal puesto, cocina paso a paso y termina.

Debe demostrar:

- JSON inicial,
- mercado dinamico,
- sustitucion,
- reevaluacion de viabilidad,
- snapshot delantal,
- cocina activa,
- siguiente paso,
- cierre.

### Caso 2 - Plato no viable

Usuario quiere Beef Wellington para 4, nivel principiante, solo tiene sarten, sin horno.

Debe demostrar:

- evaluacion no viable,
- explicacion no complaciente,
- alternativa ejecutable,
- nuevo plan viable.

### Caso 3 - Escala/equipamiento

Usuario quiere risotto para 10, tiene olla pequena y una hornilla.

Debe demostrar:

- deteccion de problema de escala,
- propuesta de tandas o cambio de plato,
- estrategia secuencial.

### Caso 4 - Cocina activa con error

Durante cocina, usuario dice: “se me quemo el ajo”.

Debe demostrar:

- router cocina activa -> rescate culinario,
- instrucciones cortas,
- actualizacion de plan/log.

### Caso 5 - Silencio critico vs silencio simple

Simular timestamps o comandos:

- paso simple: cortar cebolla -> esperar;
- paso critico: sellar carne -> check-in activo.

---

## 15. Estructura de repositorio recomendada

```text
chefgraph/
  README.md
  requirements.txt
  .env.example
  app.py                         # CLI demo o Streamlit/FastAPI opcional
  chefgraph/
    __init__.py
    state.py                     # Pydantic/TypedDict del estado
    graph.py                     # construccion LangGraph
    nodes.py                     # funciones de nodos
    routers.py                   # routers inferidos por LLM
    prompts.py                   # prompts del sistema
    memory.py                    # update logs, summaries
    tools.py                     # consulta JSON/SQLite mock
    models.py                    # seleccion de modelo small/strong
    utils.py                     # parse_json, timestamps, helpers
  data/
    techniques.json
    substitutions.json
    equipment_rules.json
  tests/
    test_state.py
    test_routes.py
    test_scenarios.py
  examples/
    conversation_full_market.md
    conversation_non_viable.md
    conversation_active_error.md
```

---

## 16. Implementacion minima viable

Prioridad 1:

- CLI conversacional en terminal.
- LangGraph real con nodos.
- Estado persistente en memoria durante una sesion.
- JSON vivo actualizado por LLM.
- Base JSON local como herramienta externa.
- Router pre-cocina por LLM.
- Router cocina activa por LLM.
- Conversacion de prueba completa.

Prioridad 2:

- Tests basicos.
- Guardado de logs en archivo JSON.
- Simulacion de silencio con timestamps.

Prioridad 3:

- Frontend movil simple.
- Voz.
- Imagenes explicativas o analisis de fotos.

---

## 17. Criterios de aceptacion

El proyecto se considera listo cuando:

- Ejecuta una conversacion completa desde intencion hasta cierre.
- Tiene al menos 4 nodos LangGraph reales.
- Tiene al menos una arista condicional.
- Tiene routing inferido por LLM.
- Mantiene memoria conversacional y estado estructurado.
- Usa fuente externa JSON/SQLite/API mock.
- Genera y actualiza JSON estructurado.
- Tiene `change_log` y `cooking_log`.
- Hace handoff delantal.
- Diferencia pre-cocina y cocina activa.
- Maneja mercado dinamico.
- Maneja plato no viable.
- Maneja errores durante cocina.
- Tiene una conversacion de prueba completa documentada.

---

## 18. Decisiones tecnicas sugeridas

- Usar `langgraph` para el grafo.
- Usar `langchain-openai` o cliente OpenAI directo para llamadas LLM.
- Usar Pydantic para validar salidas JSON.
- Usar `json_repair` o helper `_parsear_json()` para robustez.
- Usar JSON local inicialmente antes de SQLite.
- Guardar cada version de `plan_actual` en `change_log`.
- Mantener las respuestas conversacionales separadas de los nodos de extraccion JSON.

---

## 19. Anti-requisitos

No hacer en la primera version:

- RAG vectorial complejo con Qdrant si retrasa el MVP.
- Frontend antes de tener grafo funcional.
- Voz antes de tener estado y handoff.
- Imagenes generadas antes de tener cocina activa robusta.
- Recetas hardcodeadas como flujo fijo.
- Un unico prompt gigante que haga todo.

---

## 20. Prompt inicial sugerido para Codex

```text
Lee este master doc y construye el MVP de ChefGraph.
Primero crea la estructura de carpetas y archivos.
Despues implementa el estado central con Pydantic o TypedDict.
Luego implementa la base de conocimiento mock en JSON.
Despues crea los nodos y routers de LangGraph.
Finalmente crea una demo CLI que ejecute el Caso 1 completo y deje logs visibles del JSON vivo, change_log y cooking_log.
Prioriza que el codigo corra de punta a punta antes de embellecerlo.
```

---

## 21. Nota de producto

ChefGraph debe sonar como un chef realista, no como un generador de recetas complaciente.

Frase guia:

> No quiero venderte una receta que luego te deje tirado en la cocina. Con lo que tienes, te propongo una version ejecutable.
