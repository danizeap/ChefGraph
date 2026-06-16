"""Routers inferidos por LLM (capacidad llm-routing), con guardas deterministas.

Son nodos reales del grafo: el LLM decide el siguiente nodo analizando el estado y la
conversacion (NO un `if` fijo sobre un booleano). Encima del LLM aplicamos tres ideas que
adoptamos de la version paralela de Pablo (YesChef), endureciendo el enrutamiento:

  - ESCALERA DE OVERRIDES deterministas ANTES del LLM para las transiciones obvias por estado
    (ahorra llamadas y elimina no-determinismo). Solo con LLM real: en `mock` el estado no se
    rellena, asi que cortocircuitar haria bucles; ademas hace bail seguro a LLM ante cualquier
    señal ambigua (consulta general, "listo para cocinar").
  - GUARD ANTI-RETROCESO sobre la salida del LLM: si el LLM vuelve a un nodo de captura de datos
    ya completos (con plan ya hecho y sin info nueva), reescribimos hacia adelante. Mata la clase
    de bug de bucle/re-pregunta.
  - PROCEDENCIA de la ruta (`router_mode`) registrada en `runtime` (trazabilidad/telemetria barata).

El vocabulario del LLM se mapea a los nodos reales, con un nodo de respaldo seguro.
"""

from __future__ import annotations

from typing import Any, Optional

from . import memory as mem
from .llm import obtener_cliente
from .nodes import _resumen, _ultimo_usuario, _paso_actual, _faltantes_precocina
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

# --- Guardas deterministas (idea de YesChef) ----------------------------------

# Señales que requieren JUICIO del LLM (no cortocircuitar): consulta general o listo-para-cocinar.
PALABRAS_CONSULTA = ("?", "¿", "dame", "recomienda", "recomiénd", "sugiere", "sugerenc", "ideas",
                     "qué plato", "que plato", "cuál", "cual", "cómo se", "como se", "de dónde",
                     "de donde", "diferencia entre", "qué es", "que es", "platos ")
PALABRAS_LISTO = ("delantal", "empezar", "empecemos", "a cocinar", "ya estoy en casa", "estoy en casa",
                  "listo para cocinar", "manos a la obra", "a la cocina", "vamos alla", "vamos allá")
PALABRAS_MERCADO = ("mercado", "supermercado", "super ", "comprar", "compré", "compre", "lista de la compra",
                    "no encontré", "no encontre", "no había", "no habia", "agotad", "sustitu", "tienda")
PALABRAS_ERROR_COCINA = ("se me quemó", "se me quemo", "se quemó", "se quemo", "quemad", "se pegó", "se pego",
                         "se pasó", "se paso", "está crudo", "esta crudo", "se cortó", "se corto", "se me cayó")


def _tiene(m: str, palabras) -> bool:
    return any(p in m for p in palabras)


def _override_pre(e, m: str) -> Optional[tuple[str, str]]:
    """Regla determinista SEGURA antes del LLM. Devuelve (nodo, router_mode) o None (consultar al LLM)."""
    if _tiene(m, PALABRAS_CONSULTA) or _tiene(m, PALABRAS_LISTO):
        return None  # consulta_general / handoff (con su clasificador de 'listo'): que decida el LLM
    if (e.mercado.estado == "en_curso" or _tiene(m, PALABRAS_MERCADO)) and (e.plan_actual.pasos or e.ingredientes.faltantes):
        return ("mercado", "override_mercado")
    if not e.plan_actual.pasos:  # marcha hacia adelante por la planificacion
        if _faltantes_precocina(e):
            return ("planificacion", "override_faltan_basicos")
        if e.viabilidad.estado is None:
            return ("evaluacion_viabilidad", "override_viabilidad")
        if e.viabilidad.estado in ("viable", "adaptable"):
            return ("plan_provisional", "override_plan")
    return None  # con plan ya hecho o viabilidad ambigua: decision sutil -> LLM


def _registrar_ruta(e, nodo: str, modo: str, razon: Optional[str]) -> None:
    e.runtime.ruta_nodo = nodo
    e.runtime.ruta_modo = modo
    e.runtime.ruta_razon = (razon[:160] if razon else None)


def router_pre(state: dict[str, Any]) -> dict[str, Any]:
    e = state["estado"]
    if state.get("evento") == "silencio":
        _registrar_ruta(e, FALLBACK_PRE, "deterministico_silencio", "silencio fuera de cocina activa")
        return {"estado": e, "next": FALLBACK_PRE}  # silencio fuera de cocina activa: no-op suave

    m = (_ultimo_usuario(e) or "").lower()
    cli = obtener_cliente()
    # Overrides deterministas SOLO con LLM real (en mock el estado no se rellena -> no cortocircuitar).
    if cli.provider != "mock":
        ov = _override_pre(e, m)
        if ov:
            nodo, modo = ov
            _registrar_ruta(e, nodo, modo, "regla determinista por estado")
            return {"estado": e, "next": nodo}

    flags = (
        f"faltan_basicos={bool(_faltantes_precocina(e))}; "
        f"viabilidad_evaluada={e.viabilidad.estado is not None}; "
        f"plan_generado={bool(e.plan_actual.pasos)}; "
        f"faltan_ingredientes={bool(e.ingredientes.faltantes)}; "
        f"mercado_estado={e.mercado.estado}"
    )
    user = f"Estado: {_resumen(e)}\nFlags: {flags}\nUltimo mensaje: \"{_ultimo_usuario(e)}\""
    data = _parsear_json(cli.chat(PROMPT_ROUTER_PRE, user, tag="router_pre", json_mode=True))
    if data.get("updates"):
        e = mem.aplicar_updates(e, data["updates"])
    nodo = MAPA_PRE.get(str(data.get("next_node")), FALLBACK_PRE)
    modo = cli.ultimo_modo
    razon = data.get("reason")
    # Guard anti-retroceso: el LLM vuelve a capturar datos ya completos con plan hecho y sin info nueva.
    if nodo == "planificacion" and e.plan_actual.pasos and not _faltantes_precocina(e) and not data.get("updates"):
        nodo = "confirmacion_final" if e.viabilidad.estado == "viable" else "evaluacion_viabilidad"
        modo = "anti_retroceso"
        razon = "El LLM retrocedia a capturar datos ya completos"
    _registrar_ruta(e, nodo, modo, razon)
    return {"estado": e, "next": nodo}


def router_activa(state: dict[str, Any]) -> dict[str, Any]:
    e = state["estado"]
    if state.get("evento") == "silencio":
        # Evento de reloj: decision DETERMINISTA por criticidad (sin gastar una llamada al LLM).
        crit = (e.estado_cocina.criticidad_paso or "").lower()
        p_act = _paso_actual(e)
        nodo = "checkin_activo" if (crit == "alta" or (p_act is not None and p_act.punto_no_retorno)) else "esperar"
        _registrar_ruta(e, nodo, "deterministico_silencio", "evento de reloj por criticidad")
        return {"estado": e, "next": nodo}

    m = (_ultimo_usuario(e) or "").lower()
    # Override seguro (sirve incluso en mock): un reporte de error/accidente -> rescate culinario.
    if _tiene(m, PALABRAS_ERROR_COCINA):
        _registrar_ruta(e, "rescate_culinario", "override_rescate", "reporte de error en cocina")
        return {"estado": e, "next": "rescate_culinario"}

    p = _paso_actual(e)
    log_reciente = e.cooking_log[-3:]
    user = (
        f"Estado: {_resumen(e)}\nPaso actual: {p.nombre if p else None} "
        f"(criticidad={e.estado_cocina.criticidad_paso}, punto_no_retorno={p.punto_no_retorno if p else None})\n"
        f"Log reciente: {log_reciente}\nUltimo mensaje: \"{_ultimo_usuario(e)}\""
    )
    cli = obtener_cliente()
    data = _parsear_json(cli.chat(PROMPT_ROUTER_ACTIVA, user, modo="cocina_activa", tag="router_activa", json_mode=True))
    if data.get("updates"):
        e = mem.aplicar_updates(e, data["updates"])
    nodo = MAPA_ACTIVA.get(str(data.get("next_node")), FALLBACK_ACTIVA)
    _registrar_ruta(e, nodo, cli.ultimo_modo, data.get("reason"))
    return {"estado": e, "next": nodo}
