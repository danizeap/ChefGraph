# Para el profesor — ChefGraph (construido con Drydock / SDD)

Hola 👋 Somos **Daniel Paez** y **Pablo Trigo**. ChefGraph es un agente de cocina con **LangGraph**
que planifica, valida y guía un **plan de cocina vivo** en 3 fases (Planificación → Compras → Cocina),
con mercado dinámico, *delantal* deliberado y check-ins por silencio en tiempo real.

Pero hay una segunda capa que nos importa que veas: **lo construimos de principio a fin con Drydock**,
el framework SDD+ que montamos **sobre el SDD que tú nos compartiste**. Por eso te proponemos evaluarlo
en dos pasos: **primero el proceso (Drydock), luego la demo.**

> ⚡ **Lo más rápido:** copia el prompt de [`docs/PROMPT_PROFESOR.md`](docs/PROMPT_PROFESOR.md) y pégalo
> en Claude Code con el repo abierto — te da el tour de Drydock, configura tu clave y deja la demo viva
> en su propia ventana (sin que se caiga la conexión).

> 🆕 **Novedad (post-entrega):** seguimos puliendo después de entregar. La web en tiempo real ahora
> muestra el **plan vivo** en una barra lateral, y añadimos una **UI visual** del plan (Streamlit,
> `run_ui`). El prompt que te enviamos **sigue funcionando igual** — esto solo añade.

---

## 1) Drydock primero — ábrelo en Claude Code (≈5 min) ⭐

Drydock viene **incorporado** en `.claude/` (skills, comandos, el subagente `verifier`, hooks): se
carga solo al abrir la carpeta en Claude Code. No hay que instalar nada.

1. Abre esta carpeta en **Claude Code**.
2. Pídele directamente: **«Guíame por Drydock y cómo lo usamos en este proyecto.»** Está preparado para
   darte el tour (ver `CLAUDE.md`).
3. O recórrelo tú, en este orden:
   - [`docs/DRYDOCK.md`](docs/DRYDOCK.md) — la historia: tu SDD → nuestro Drydock, y qué añade.
   - [`sdd-plus/specs/capabilities/`](sdd-plus/specs/capabilities/) — las **especificaciones vivas**: la fuente de verdad. El código las implementa.
   - [`sdd-plus/changes/chefgraph-mvp/`](sdd-plus/changes/chefgraph-mvp/) — el **paquete de cambio**: brief, plan, tasks, decisiones, verificación.
   - [`SPEC-REVIEW.md`](sdd-plus/specs/SPEC-REVIEW.md) y [`BUGHUNT-REVIEW.md`](sdd-plus/specs/BUGHUNT-REVIEW.md) — las **revisiones adversariales** y cómo se corrigieron.
4. Ejecútalo en vivo:
   - `/status` — el cambio activo y sus tareas.
   - `/verify chefgraph-mvp` — verifica artefactos + cobertura de specs y lanza el subagente `verifier`.

Lo que verás es el rastro **specs → código → verificación**, no solo el resultado final.

---

## 2) La demo — ejecútala

### Sin instalar nada / sin clave
Lee las **5 conversaciones reales** (con `gpt-5.5`) en [`examples/`](examples/), empezando por
[`conversation_full_market.md`](examples/conversation_full_market.md). O ejecútalo en modo `mock`
(sin clave, sin red): `python app.py --scenario caso1 --mock` — corre de principio a fin y no se rompe.

### Con tu clave (recomendado — la experiencia completa)

```powershell
pip install -r requirements.txt
```

Crea **`.env`** en la raíz con tu clave y **el modelo que tenga tu cuenta** (`gpt-4o-mini` funciona en
cualquier clave; nosotros probamos con `gpt-5.5`):

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-tu-clave-aqui
PRE_COOKING_MODEL=gpt-4o-mini
ACTIVE_COOKING_MODEL=gpt-4o
```

| Quiero… | Comando |
| --- | --- |
| **Hablar con él** (conversación libre) | `python app.py` — p. ej. *"quiero risotto para 6, soy principiante"*, o *"dame 5 platos italianos fáciles"* |
| **Tiempo real (web)** | doble clic en **`run_server.bat`** (o `uvicorn server:app`) → http://127.0.0.1:8000 · ahora con **barra lateral del plan vivo** · escribe **`demo`** para ver el check-in automático por silencio en ~5s |
| **Ver el plan vivo (UI visual)** 🆕 | doble clic en **`run_ui.bat`** (o `streamlit run ui.py`) → http://localhost:8501 · barra lateral con fase, pasos e ingredientes (pega tu clave o usa `.env`) |
| **Casos de principio a fin** | `python app.py --scenario caso1` (`caso1`..`caso5`, o `qa`) |
| **Notebook** | abre `demo.ipynb` → *Ejecutar todo* |
| **Tests** | `python -m pytest -q` (40, corren en mock, sin clave) |

---

## Requisitos de la práctica — dónde está cada uno

| Requisito | Dónde |
| --- | --- |
| LangGraph con ≥4 nodos y ≥1 arista condicional | `chefgraph/graph.py` (**19 nodos, 34 aristas condicionales**) |
| **Routing inferido por LLM** | `chefgraph/routers.py` (router pre-cocina y cocina-activa) |
| RAG sobre fuente externa | `data/*.json` + `chefgraph/knowledge.py` |
| Memoria conversacional | `chefgraph/state.py` (`messages` + `plan_actual` + `change_log`/`cooking_log`) **+ memoria ENTRE sesiones** (`chefgraph/memory_store.py`) |
| Conversación de prueba completa | [`examples/`](examples/) (5 transcripciones reales con gpt-5.5) |
| Robustez | corre con o sin clave; validadores tolerantes; 40 tests |
| **SDD (puntúa positivamente)** | todo lo de la sección 1 |
