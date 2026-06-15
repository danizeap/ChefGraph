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
python app.py            # demo interactiva
python app.py --scenario caso1   # Caso 1 con guion de principio a fin
```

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
| Memoria conversacional + estado estructurado | `chefgraph/state.py` — `messages` + plan vivo + `change_log`/`cooking_log` |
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
