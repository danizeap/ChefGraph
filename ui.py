"""Interfaz web visual de ChefGraph (Streamlit) — el "plan vivo" en una barra lateral.

Es la cara bonita del MISMO motor que el CLI y el servidor en tiempo real: usa `ChefGraph`
(grafo LangGraph + estado Pydantic) y pinta su `snapshot_ui()` en la barra lateral mientras
charlas. La idea (de la versión de Pablo) montada sobre nuestro backend endurecido.

Ejecutar:
    pip install -r requirements.txt
    streamlit run ui.py
    # abre http://localhost:8501

Sin clave funciona en modo demo (mock). Con clave (en la barra lateral o en .env) usa el LLM real.
Para el check-in automático por silencio en tiempo real, usa el servidor web (`server.py`, puerto 8000):
Streamlit es petición/respuesta y no puede "empujar" mensajes solo.
"""

from __future__ import annotations

import os

import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

from chefgraph import memory_store
from chefgraph.graph import ChefGraph
from chefgraph.llm import reiniciar_cliente
from chefgraph.prompts import WELCOME

# Memoria persistida entre sesiones (local, gitignored). El agente "te recuerda" la proxima vez.
MEMORIA_PATH = os.getenv("CHEFGRAPH_MEMORY", "data/memory.local.json")


def _nueva_sesion() -> ChefGraph:
    cg = ChefGraph()
    st.session_state._mem = memory_store.cargar(MEMORIA_PATH)
    cg.estado = memory_store.aplicar(cg.estado, st.session_state._mem)
    st.session_state._mem_aplicada = memory_store.aplicado_algo(st.session_state._mem)
    return cg

st.set_page_config(page_title="ChefGraph", page_icon="🍳", layout="wide", initial_sidebar_state="expanded")

# Fase -> (etiqueta con icono, color, "qué hacer ahora"). Coincide con la web en tiempo real.
FASES = {
    "pre_cocina": ("📝 Planificación", "#f5a623",
                   "Cuéntame qué quieres cocinar, para cuántas personas, tu nivel y el tiempo que tienes."),
    "cierre_pre_cocina": ("🔵 Listo para cocinar", "#3498db",
                          "Cuando tengas todo y estés en casa, dime «listo» para ponerte el delantal y empezar."),
    "mercado": ("🛒 Compras", "#e67e22",
                "Ve a por lo que falta. Avísame si algo no estaba y qué compraste: te busco una sustitución."),
    "cocina_activa": ("👨‍🍳 Cocina", "#27ae60",
                      "Sigue los pasos. Si te quedas en silencio en un paso crítico, te hago un check-in automático."),
}
CRIT = {"alta": "🔴", "media": "🟡", "baja": "🟢"}


# --- Estado de sesion ---------------------------------------------------------

if "cg" not in st.session_state:
    st.session_state.cg = _nueva_sesion()
if "msgs" not in st.session_state:
    st.session_state.msgs = []
if "api_key" not in st.session_state:
    st.session_state.api_key = os.getenv("OPENAI_API_KEY", "")


def _aplicar_clave() -> None:
    """Aplica la clave/proveedor de la barra lateral; reinicia el cliente solo si cambió."""
    key = (st.session_state.get("api_key") or "").strip()
    if st.session_state.get("_clave_aplicada") == key:
        return
    if key:
        os.environ["LLM_PROVIDER"] = "openai"
        os.environ["OPENAI_API_KEY"] = key
    else:
        os.environ["LLM_PROVIDER"] = "mock"
        os.environ.pop("OPENAI_API_KEY", None)
    reiniciar_cliente()
    st.session_state._clave_aplicada = key


def _badge(label: str, color: str) -> str:
    return (f'<span style="background:{color};color:#fff;padding:3px 11px;border-radius:12px;'
            f'font-size:13px;font-weight:600">{label}</span>')


# --- Barra lateral: el plan VIVO ----------------------------------------------

with st.sidebar:
    st.markdown("## 🍳 ChefGraph")
    st.caption("Tu chef de cabecera — el plan se actualiza contigo.")
    st.divider()

    st.text_input("API Key de OpenAI", key="api_key", type="password",
                  placeholder="sk-…", help="Opcional. Sin clave, ChefGraph funciona en modo demo (mock).")
    _aplicar_clave()
    modelo = os.getenv("ACTIVE_COOKING_MODEL") or os.getenv("PRE_COOKING_MODEL") or "gpt-4o-mini"
    if st.session_state.get("api_key", "").strip():
        st.success(f"✅ IA activa · {modelo}")
    else:
        st.warning("⚠️ Sin clave — modo demo (mock)")
    if st.session_state.get("_mem_aplicada"):
        st.caption("🧠 Te recuerdo de antes (perfil y cocina precargados).")
    st.divider()

    snap = st.session_state.cg.snapshot_ui()
    fase = snap["fase"]
    label, color, hint = FASES.get(fase, (f"⚪ {fase}", "#bbb", ""))
    st.markdown(_badge(label, color), unsafe_allow_html=True)
    if hint:
        st.caption(hint)

    u, sv = snap["usuario"], snap["servicio"]
    with st.expander("👤 Tu cocina", expanded=True):
        if sv["plato"]:
            partes = []
            if sv["personas"]:
                partes.append(f'{sv["personas"]} pers.')
            if sv["tiempo"]:
                partes.append(f'{sv["tiempo"]} min')
            st.markdown(f'**{sv["plato"]}**' + (f' · {" · ".join(partes)}' if partes else ""))
        c1, c2 = st.columns(2)
        c1.metric("Nivel", u["nivel"] or "—")
        c2.metric("Rol", u["rol"] or "—")
        if u["estres"] == "alto":
            st.warning("⚡ Estrés alto")
        if u["manos_ocupadas"]:
            st.warning("🤲 Manos ocupadas")
        if u["respuestas_cortas"]:
            st.caption("📝 Prefiere respuestas cortas")
        if sv["restricciones"]:
            st.caption("⚠️ " + " · ".join(sv["restricciones"]))
        if not sv["plato"] and not u["nivel"]:
            st.caption("Cuéntame qué quieres cocinar, para cuántos, tu nivel y tu tiempo.")

    pl = snap["plan"]
    if pl["pasos"]:
        with st.expander("📋 Plan de cocina", expanded=True):
            st.markdown(f'**{pl["receta"] or "Plan"}**'
                        + (f' · *{pl["complejidad"]}*' if pl["complejidad"] else ""))
            for p in pl["pasos"]:
                icon = CRIT.get(p["criticidad"], "⚪")
                t = f' ({p["tiempo"]} min)' if p["tiempo"] else ""
                if p["estado"] == "completado":
                    st.markdown(f'~~{icon} {p["nombre"]}{t}~~')
                elif p["id"] == pl["paso_actual"]:
                    st.markdown(f'**→ {icon} {p["nombre"]}{t}**')
                else:
                    st.markdown(f'{icon} {p["nombre"]}{t}')

    ing, mer = snap["ingredientes"], snap["mercado"]
    have = set(ing["confirmados"]) | set(ing["en_casa"]) | set(mer["comprado"])
    subs = mer["sustituciones"]
    sub_map = {s["de"]: s["a"] for s in subs}
    faltan = sorted(x for x in ing["faltantes"] if x not in have and x not in sub_map)
    esp = ing.get("esperados") or []

    def _amt(x):
        return f' ({x["cantidad"]}{" " + x["unidad"] if x.get("unidad") else ""})' if x.get("cantidad") else ""

    if have or faltan or subs or esp:
        with st.expander("🧺 Ingredientes", expanded=fase != "cocina_activa"):
            if esp:
                vistos = set()
                for x in esp:
                    nm = x.get("nombre", "")
                    if not nm:
                        continue
                    vistos.add(nm)
                    if nm in sub_map:
                        st.markdown(f"🔄 ~~{nm}~~ → **{sub_map[nm]}**{_amt(x)}")
                    elif nm in have:
                        st.markdown(f"✅ {nm}{_amt(x)}")
                    else:
                        st.markdown(f'{"🟡" if x.get("esencial") is False else "🔴"} **{nm}**{_amt(x)}')
                for i in sorted(have - vistos):
                    st.markdown(f"✅ {i}")
                for i in [f for f in faltan if f not in vistos]:
                    st.markdown(f"🔴 **{i}**")
            else:
                for i in sorted(have):
                    st.markdown(f"✅ {i}")
                for i in faltan:
                    st.markdown(f"🔴 **{i}**")
                for s in subs:
                    st.markdown(f'🔄 ~~{s["de"]}~~ → **{s["a"]}**')

    ruta, retr = snap.get("ruta", {}), snap.get("retrieval", {})
    if ruta.get("modo") or retr.get("sources"):
        with st.expander("🔧 Debug (ruta + RAG)", expanded=False):
            st.caption(f"Ruta: **{ruta.get('nodo') or '—'}** · modo `{ruta.get('modo') or '—'}`")
            if ruta.get("razon"):
                st.caption(ruta["razon"])
            fuentes = retr.get("sources") or []
            st.caption("Fuentes RAG: " + (", ".join(fuentes) if fuentes else "—"))

    st.divider()
    b1, b2 = st.columns(2)
    if b1.button("▶️ Demo cocina", use_container_width=True,
                 help="Salta a un paso crítico para ver el plan vivo en cocina."):
        st.session_state.msgs.append({"role": "assistant", "content": st.session_state.cg.iniciar_demo_cocina()})
        st.rerun()
    if b2.button("🔄 Nueva sesión", use_container_width=True):
        st.session_state.cg = _nueva_sesion()  # nueva sesión, pero seguimos recordándote
        st.session_state.msgs = []
        st.rerun()


# --- Chat principal -----------------------------------------------------------

st.title("🍳 ChefGraph")
st.markdown("*Planifica · Compra · Cocina — y nunca te quedas sin saber qué hacer.*")

if not st.session_state.msgs:
    st.info(WELCOME)

for m in st.session_state.msgs:
    with st.chat_message(m["role"], avatar="🧑‍🍳" if m["role"] == "assistant" else None):
        st.markdown(m["content"])

if prompt := st.chat_input("Escribe tu mensaje… p. ej. «quiero pasta para 2, soy principiante»"):
    st.session_state.msgs.append({"role": "user", "content": prompt})
    _aplicar_clave()
    with st.spinner("Pensando…"):
        resp = st.session_state.cg.turno(prompt)
    st.session_state.msgs.append({"role": "assistant", "content": resp})
    try:  # destila y guarda la memoria persistida (no romper el turno si falla la escritura)
        st.session_state._mem = memory_store.extraer(st.session_state.cg.estado, st.session_state.get("_mem", {}))
        memory_store.guardar(MEMORIA_PATH, st.session_state._mem)
    except Exception:
        pass
    st.rerun()
