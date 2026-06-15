# Para el profesor — cómo ejecutar y evaluar ChefGraph

**ChefGraph** es un agente conversacional de cocina con **LangGraph**: planifica, valida y guía un
**plan de cocina vivo** (JSON mutable y versionado) desde la intención del usuario, pasando por el
mercado dinámico y el *handoff del delantal*, hasta la cocina activa con check-ins por silencio.
Construido con **Desarrollo Dirigido por Especificaciones (Drydock/SDD+)**.

Autores: **Daniel Paez** y **Pablo Trigo**.

---

## 0. Sin instalar nada — lee las pruebas
Las **5 conversaciones de prueba reales** (con `gpt-5.5`) están en [`examples/`](examples/):
flujo completo con mercado y sustitución, plato no viable, escala, error a mitad de cocción, y
silencio simple vs crítico. Empieza por
[`examples/conversation_full_market.md`](examples/conversation_full_market.md).

## 1. Puesta en marcha (≈2 min)

```powershell
python -m venv .venv ; .venv\Scripts\activate     # Windows (en macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Crea un archivo **`.env`** en la raíz con tu clave. Usa **el modelo que tenga tu cuenta** —
`gpt-4o-mini` funciona en cualquier clave; nosotros probamos con `gpt-5.5`:

```dotenv
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-tu-clave-aqui
PRE_COOKING_MODEL=gpt-4o-mini
ACTIVE_COOKING_MODEL=gpt-4o
```

> **¿Sin clave?** Todo corre igual en modo `mock` (determinista, sin red): `python app.py --mock`.
> No se rompe — la robustez está garantizada.

## 2. Ejecutarlo (elige una)

| Quiero… | Comando |
| --- | --- |
| **Hablar con él** (conversación libre) | `python app.py` — p. ej. *"quiero risotto para 6, soy principiante"*, o *"dame 5 platos italianos fáciles"* |
| **Ver un caso de principio a fin** | `python app.py --scenario caso1` (`caso1`..`caso5`, o `qa`) |
| **Notebook** | abre `demo.ipynb` → *Ejecutar todo* |
| **Tiempo real (web)** | `uvicorn server:app` → http://127.0.0.1:8000 — escribe **`demo`** para ver el check-in automático por silencio en ~5s |

## 3. Tests

```powershell
python -m pytest -q     # 28 tests, corren en mock (sin clave)
```

## 4. Requisitos de la práctica — dónde está cada uno

| Requisito | Dónde |
| --- | --- |
| LangGraph con ≥4 nodos y ≥1 arista condicional | `chefgraph/graph.py` (**19 nodos, 34 aristas condicionales**) |
| **Routing inferido por LLM** | `chefgraph/routers.py` (router pre-cocina y cocina-activa) |
| RAG sobre fuente externa | `data/*.json` + `chefgraph/knowledge.py` |
| Memoria conversacional | `chefgraph/state.py` (`messages` + `plan_actual` + `change_log`/`cooking_log`) |
| Conversación de prueba completa | [`examples/`](examples/) (5 transcripciones reales) |
| Robustez | corre con o sin clave; validadores tolerantes; 28 tests |

## 5. SDD / Drydock (puntúa positivamente)

- **Specs vivas:** [`sdd-plus/specs/capabilities/`](sdd-plus/specs/capabilities/) · **paquete de cambio:** [`sdd-plus/changes/chefgraph-mvp/`](sdd-plus/changes/chefgraph-mvp/) · **revisión adversarial:** [`sdd-plus/specs/SPEC-REVIEW.md`](sdd-plus/specs/SPEC-REVIEW.md).
- **Verlo en vivo en Claude Code:** abre esta carpeta y ejecuta `/status` y `/verify chefgraph-mvp`
  (lanza el subagente `verifier`). La historia (tu SDD → Drydock) está en [`docs/DRYDOCK.md`](docs/DRYDOCK.md).
