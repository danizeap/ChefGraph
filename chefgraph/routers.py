"""Routers inferidos por LLM (capacidad llm-routing).

Son nodos reales del grafo: llaman al LLM, que decide el siguiente nodo analizando el
estado y la conversacion (NO un if fijo sobre un booleano), aplican los `updates` que
sugiera y dejan la decision en `state['next']` para que la arista condicional la use.

El vocabulario del LLM (nombres del doc maestro) se mapea a los nodos reales del grafo,
con un nodo de respaldo seguro si la salida es invalida o esta fuera de vocabulario.
"""

from __future__ import annotations

from typing import Any

from . import memory as mem
from .llm import obtener_cliente
from .nodes import _resumen, _ultimo_usuario, _paso_actual, _faltantes_precocina, _es_senal_listo
from .prompts import PROMPT_ROUTER_ACTIVA, PROMPT_ROUTER_PRE
from .utils import _parsear_json

MAPA_PRE = {
    "captura_intencion": "planificacion",
    "contexto_servicio": "planificacion",
    "perfil_usuario": "planificacion",
    "inventario_cocina": "planificacion",
    "ingredientes_casa": "planificacion",
    "evaluacion_viabilidad": "evaluacion_viabilidad",
    "adaptacion_plato": "evaluacion_viabilidad",
    "plan_provisional": "plan_provisional",
    "mercado": "mercado",
    "confirmacion_final": "confirmacion_final",
    "snapshot_delantal": "handoff",
    "handoff": "handoff",
    "consulta_general": "consulta_general",
}

MAPA_ACTIVA = {
    "explicacion_adaptada": "explicacion_adaptada",
    "siguiente_paso": "siguiente_paso",
    "esperar": "esperar",
    "checkin_activo": "checkin_activo",
    "rescate_culinario": "rescate_culinario",
    "adaptacion_durante_cocina": "adaptacion_durante_cocina",
    "punto_no_retorno": "punto_no_retorno",
    "confirmacion_critica": "confirmacion_critica",
    "cierre": "cierre",
    "consulta_general": "consulta_general",
}

FALLBACK_PRE = "planificacion"
FALLBACK_ACTIVA = "checkin_activo"  # rama segura que no avanza


def router_pre(state: dict[str, Any]) -> dict[str, Any]:
    e = state["estado"]
    if state.get("evento") == "silencio":
        return {"estado": e, "next": FALLBACK_PRE}  # silencio fuera de cocina activa: no-op suave
    flags = (
        f"faltan_basicos={bool(_faltantes_precocina(e))}; "
        f"viabilidad_evaluada={e.viabilidad.estado is not None}; "
        f"plan_generado={bool(e.plan_actual.pasos)}; "
        f"faltan_ingredientes={bool(e.ingredientes.faltantes)}; "
        f"mercado_estado={e.mercado.estado}"
    )
    user = f"Estado: {_resumen(e)}\nFlags: {flags}\nUltimo mensaje: \"{_ultimo_usuario(e)}\""
    data = _parsear_json(obtener_cliente().chat(PROMPT_ROUTER_PRE, user, tag="router_pre", json_mode=True))
    if data.get("updates"):
        e = mem.aplicar_updates(e, data["updates"])
    nodo = MAPA_PRE.get(str(data.get("next_node")), FALLBACK_PRE)
    # Red de seguridad determinista para la transicion al delantal (spec handoff-delantal):
    # el LLM clasifica la senal de "listo"; si hay plan y el usuario dice que esta listo, vamos a handoff.
    if e.plan_actual.pasos and _es_senal_listo(_ultimo_usuario(e)):
        nodo = "handoff"
    return {"estado": e, "next": nodo}


def router_activa(state: dict[str, Any]) -> dict[str, Any]:
    e = state["estado"]
    if state.get("evento") == "silencio":
        # Evento de reloj: decision DETERMINISTA por criticidad (sin gastar una llamada al LLM).
        crit = (e.estado_cocina.criticidad_paso or "").lower()
        p_act = _paso_actual(e)
        if crit == "alta" or (p_act is not None and p_act.punto_no_retorno):
            return {"estado": e, "next": "checkin_activo"}
        return {"estado": e, "next": "esperar"}
    p = _paso_actual(e)
    log_reciente = e.cooking_log[-3:]
    user = (
        f"Estado: {_resumen(e)}\nPaso actual: {p.nombre if p else None} "
        f"(criticidad={e.estado_cocina.criticidad_paso}, punto_no_retorno={p.punto_no_retorno if p else None})\n"
        f"Log reciente: {log_reciente}\nUltimo mensaje: \"{_ultimo_usuario(e)}\""
    )
    data = _parsear_json(obtener_cliente().chat(PROMPT_ROUTER_ACTIVA, user, modo="cocina_activa", tag="router_activa", json_mode=True))
    if data.get("updates"):
        e = mem.aplicar_updates(e, data["updates"])
    nodo = MAPA_ACTIVA.get(str(data.get("next_node")), FALLBACK_ACTIVA)
    return {"estado": e, "next": nodo}
