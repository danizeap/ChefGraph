# ChefGraph 🍳

> *"No voy a venderte una receta que te deje tirado en la cocina. Con lo que tienes, aquí tienes una versión que de verdad puedes sacar adelante."*

**ChefGraph** es un agente de cocina conversacional y adaptativo construido con **LangGraph**. No es un
chatbot de recetas: construye, valida y ejecuta un **plan de cocina vivo** (un JSON mutable y
versionado) a partir de tu primera intención en lenguaje natural, pasando por el mercado, hasta llegar al
acompañamiento en tiempo real mientras cocinas. El momento característico es el **handoff delantal**: antes
del delantal *diseña y valida* el plan; después del delantal *guía la ejecución y
rescata los errores*.

Creado para el proyecto final de agente conversacional de LangGraph, y desarrollado con
**Desarrollo Guiado por Especificaciones (Spec-Driven Development)** mediante [Drydock](docs/DRYDOCK.md).

> 👩‍🏫 **¿Eres el profesor?** Empieza por **[`PARA_EL_PROFESOR.md`](PARA_EL_PROFESOR.md)** — primero ver
> Drydock en Claude Code, luego ejecutar la demo. Todo en minutos.

---

## Cómo evaluar este proyecto

Elige la vía que prefieras: todas funcionan:

| Si quieres… | Haz esto | Necesitas |
| --- | --- | --- |
| **Solo leerlo** | Explora el código + [`sdd-plus/specs/`](sdd-plus/specs/) + la transcripción registrada en [`examples/`](examples/) | nada |
| **Ver la conversación de prueba completa sin ejecutar nada** | Abre [`examples/conversation_full_market.md`](examples/) | nada |
| **Ejecutar la demo con un LLM real** | `python app.py` tras configurar tu clave (más abajo) | Python + una clave de API |
| **Ejecutar la demo sin ninguna clave** | `LLM_PROVIDER=mock python app.py` — el grafo se ejecuta de principio a fin sobre un LLM falso determinista | Solo Python |
| **Experimentar Drydock (nuestro framework de SDD) en directo** | Abre esta carpeta en **Claude Code** y ejecuta `/drydock:status` y luego `/drydock:verify` | Claude Code |

> **No** necesitas Claude Code para ejecutar o evaluar ChefGraph: es un programa de Python normal.
> Claude Code es solo la forma opcional de ver a [Drydock](docs/DRYDOCK.md) dirigir el proyecto.

---

## Inicio rápido

```bash
# 1. (recomendado) crea un entorno virtual
python -m venv .venv && . .venv/Scripts/activate      # Windows
# python -m venv .venv && source .venv/bin/activate   # macOS/Linux

# 2. instala las dependencias
pip install -r requirements.txt

# 3. configura tu clave (consulta ".env" más abajo) — o sáltatelo y usa el modo mock
python app.py                    # interactivo (Nivel 1: silencio dirigido por input-timeout)
python app.py --reloj            # interactivo (Nivel 2: reloj de fondo que hace check-ins solo)
python app.py --scenario caso1   # Caso 1 con guion de principio a fin
uvicorn server:app               # Nivel 3: web en tiempo real (plan vivo + check-ins) -> http://127.0.0.1:8000
streamlit run ui.py              # UI visual del plan vivo (dashboard)              -> http://localhost:8501
```

### Modos en tiempo real (silencio wall-clock)

Durante la cocina activa, ChefGraph hace **check-in solo en pasos críticos** (sellar, freír, caramelo)
y te **deja en paz en pasos simples** (cortar, hervir). El seguimiento del silencio es por reloj real,
con tres drivers que comparten el mismo núcleo (un "evento de silencio" enrutado de forma determinista):

- **Nivel 1** — `python app.py`: el input tiene un timeout igual a la ventana del paso; si callas en un paso crítico, salta el check-in.
- **Nivel 2** — `python app.py --reloj`: un hilo de fondo vigila el silencio y te hace check-in solo, mientras escribes con normalidad.
- **Nivel 3** — `uvicorn server:app`: servidor web (WebSocket) que **empuja** el check-in al navegador en tiempo real. La **voz** es la misma arquitectura sustituyendo el texto por audio + detección de actividad de voz (VAD).

Detalle en la capacidad `wall-clock-silence` (`sdd-plus/specs/capabilities/`).

### Ver el plan vivo (interfaces visuales)

El plan vivo (fases, pasos, ingredientes, sustituciones) es **observable**: dos caras del mismo motor
`ChefGraph`, que leen el mismo `snapshot_ui()` del estado, así que muestran exactamente lo mismo.

- **Web en tiempo real** — `uvicorn server:app` (o `run_server.bat` / `run_server.command`) → http://127.0.0.1:8000.
  Chat + barra lateral del plan vivo, y **empuja** el check-in por silencio. Escribe `demo` para verlo en ~5 s.
- **UI visual (Streamlit)** — `streamlit run ui.py` (o `run_ui.bat` / `run_ui.command`) → http://localhost:8501.
  Vista "dashboard" del plan: fase y qué hacer ahora, usuario, pasos con criticidad e ingredientes con sustituciones.
  Pega tu clave en la barra lateral o usa `.env`; sin clave funciona en modo demo (mock).

### Configuración (`.env`)

Crea un archivo llamado **`.env`** en la raíz del proyecto con este contenido (esta es la
plantilla `.env.example` — intencionadamente *no* se incluye en el control de versiones, y nuestra salvaguarda de secretos de SDD
incluso impide que los agentes lo escriban):

```dotenv
# openai | anthropic | mock
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
PRE_COOKING_MODEL=gpt-4o-mini
ACTIVE_COOKING_MODEL=gpt-4o
```

Si `LLM_PROVIDER` indica un proveedor real pero no se encuentra ninguna clave, ChefGraph **recurre a
`mock`** con una advertencia, de modo que la demo nunca falla de forma crítica.

---

## Cómo cumple los requisitos

| Requisito | Dónde |
| --- | --- |
| LangGraph, ≥4 nodos, ≥1 arista condicional | `chefgraph/graph.py` |
| **Enrutamiento inferido por el LLM** (no un `if` clásico) | `chefgraph/routers.py` — routers de pre-cocina + cocina-activa |
| RAG sobre una fuente externa (JSON/BD mock) | `data/*.json` + helpers de recuperación de `chefgraph/tools.py` |
| Memoria conversacional + estado estructurado | `chefgraph/state.py` — `messages` + plan vivo + `change_log`/`cooking_log` · **memoria entre sesiones** en `chefgraph/memory_store.py` |
| Genera y actualiza JSON estructurado | el plan vivo, versionado en cada cambio |
| Handoff del delantal; pre-cocción frente a cocción activa | `chefgraph/nodes.py` (handoff) + cambio de modelo |
| Robusto ante entradas inesperadas | `_parsear_json()` + fallback a mock + fallbacks de los routers |
| Conversación de prueba completa y documentada | `examples/` |
| **Desarrollo Guiado por Especificaciones (bonus)** | [`docs/DRYDOCK.md`](docs/DRYDOCK.md) + `sdd-plus/` |

---

## Estructura del proyecto

```text
Chefgraph/
├── README.md
├── PROJECT_CONTEXT.md          # qué es ChefGraph y por qué (ancla de SDD)
├── requirements.txt
├── app.py                      # punto de entrada de la demo por CLI
├── server.py                   # Nivel 3: web en tiempo real (WebSocket) — plan vivo + check-ins
├── ui.py                       # UI visual del plan vivo (Streamlit)
├── web/index.html              # página de la web en tiempo real (chat + barra lateral del plan)
├── run_server.* / run_ui.*     # lanzadores (Mac .command / Windows .bat)
├── chefgraph/                  # el paquete: estado, grafo, nodos, routers, prompts, tools, ...
├── data/                       # base de conocimiento JSON (la fuente del RAG)
├── tests/                      # escenarios de pytest
├── examples/                   # conversaciones de prueba completas registradas
├── docs/
│   ├── DRYDOCK.md              # cómo se construyó con SDD + cómo ejecutarlo en directo
│   ├── CHEFGRAPH_MASTER_DOC.md # la especificación de diseño original
│   └── chefgraph_v1_2_flowchart.png
└── sdd-plus/                   # los artefactos del Desarrollo Guiado por Especificaciones (markdown plano)
    ├── specs/capabilities/     # especificaciones vivas de capacidades
    ├── changes/                # paquetes de cambio (brief, plan, tareas, verificación)
    └── standards/              # estándares de ingeniería
```

## Autores

- Daniel Paez
- Pablo Trigo
