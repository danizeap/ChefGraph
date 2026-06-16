"""Funciones de nodo del grafo de ChefGraph.

Arquitectura por turno: cada invocacion del grafo procesa UN mensaje del usuario.
`ingesta` registra el mensaje y extrae estado; luego una arista condicional (los routers
LLM, en routers.py) elige el nodo manejador; el nodo produce una respuesta y actualiza el
estado; el turno termina en END. El bucle conversacional vive en app.py.

Cada nodo recibe y devuelve el GraphState: {"estado": ChefState, "mensaje": str, "respuesta": str}.
"""

from __future__ import annotations

import re
from typing import Any

from . import knowledge as kb
from . import memory as mem
from .llm import obtener_cliente
from .prompts import (
    PROMPT_CONVERSACION,
    PROMPT_EXTRACTOR,
    PROMPT_LISTO_COCINAR,
    PROMPT_PLAN,
    PROMPT_QA,
    PROMPT_SNAPSHOT,
    PROMPT_VIABILIDAD,
)
from .state import ChefState, EVENTO_SILENCIO, Paso
from .utils import _parsear_json, ahora_iso

# Condiciones que el delantal exige (capacidad handoff-delantal).
CONDICIONES_HANDOFF = [
    ("plato_o_alternativa_confirmada", lambda e: bool(e.servicio.plato_deseado)),
    ("personas_confirmadas", lambda e: e.servicio.personas is not None),
    ("nivel_usuario_confirmado", lambda e: bool(e.usuario.nivel_cocina)),
    ("equipamiento_confirmado", lambda e: bool(e.cocina_disponible.fuentes_calor or e.cocina_disponible.electrodomesticos or e.cocina_disponible.utensilios)),
    ("ingredientes_finales_confirmados", lambda e: bool(e.ingredientes.confirmados_finales) or not e.ingredientes.faltantes),
    ("restricciones_consideradas", lambda e: e.viabilidad.estado is not None),
    ("tiempo_presupuesto_considerados", lambda e: e.viabilidad.estado is not None),
    ("receta_viable", lambda e: e.viabilidad.estado in ("viable", "adaptable")),
    ("plan_generado", lambda e: bool(e.plan_actual.pasos)),
]


def _cli():
    return obtener_cliente()


def _resumen(e: ChefState) -> str:
    s = e.servicio
    equipo = e.cocina_disponible.fuentes_calor + e.cocina_disponible.electrodomesticos
    return (
        f"fase={e.fase_actual}; plato={s.plato_deseado}; personas={s.personas}; "
        f"tiempo_min={s.tiempo_disponible_min}; presupuesto={s.presupuesto}; "
        f"restricciones={s.restricciones}; ocasion={s.ocasion}; nivel={e.usuario.nivel_cocina}; "
        f"equipo={equipo}; en_casa={e.ingredientes.en_casa}; faltantes={e.ingredientes.faltantes}; "
        f"finales={e.ingredientes.confirmados_finales}; viabilidad={e.viabilidad.estado}"
    )


def _ultimo_usuario(e: ChefState) -> str:
    for m in reversed(e.messages):
        if m.get("role") == "user":
            return m.get("content", "")
    return ""


# Confirmacion explicita por palabra completa (evita que "si" case dentro de "siguiente").
_CONFIRMA = re.compile(
    r"\b(s[ií]|hecho|listo|lista|ya|confirmo|vale|ok|okay|dale|adelante|procede|hazlo|claro)\b",
    re.IGNORECASE,
)


def _confirma(texto: str) -> bool:
    return bool(_CONFIRMA.search(texto or ""))


def _usuario_listo_ahora(e: ChefState) -> bool:
    """Clasifica con el LLM si el usuario esta listo para cocinar AHORA (en casa, ya), no 'luego'."""
    out = _parsear_json(
        _cli().chat(PROMPT_LISTO_COCINAR, f'Mensaje del usuario: "{_ultimo_usuario(e)}"', tag="listo", json_mode=True)
    )
    return bool(out.get("listo"))


def _conversar(e: ChefState, instruccion: str, modo: str = "pre_cocina") -> str:
    nivel = e.usuario.nivel_cocina or "intermedio"
    cortas = e.usuario.estado_actual.manos_ocupadas or e.usuario.estado_actual.prefiere_respuestas_cortas
    user = (
        f"Nivel del usuario: {nivel}. {'Responde MUY corto y manos libres. ' if cortas else ''}"
        f"Estado: {_resumen(e)}. Ultimo mensaje del usuario: \"{_ultimo_usuario(e)}\". "
        f"Instruccion: {instruccion}"
    )
    return _cli().chat(PROMPT_CONVERSACION, user, modo=modo, tag="conversacion")


def _responder(e: ChefState, texto: str, *, respuesta_clave: str = "respuesta") -> dict[str, Any]:
    mem.anadir_mensaje(e, "assistant", texto)
    return {"estado": e, respuesta_clave: texto}


def _norm_paso(p: dict[str, Any], fallback_id: int) -> dict[str, Any]:
    campos = set(Paso.model_fields.keys())
    out = {k: v for k, v in p.items() if k in campos}
    out.setdefault("id", p.get("id", fallback_id))
    out.setdefault("nombre", p.get("nombre", f"Paso {out['id']}"))
    req = out.get("requiere")
    if not isinstance(req, dict):
        out["requiere"] = {}
    return out


# --- Ingesta ------------------------------------------------------------------

def ingesta(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    msg = state.get("mensaje", "")
    if msg == EVENTO_SILENCIO:
        # Evento de reloj (driver wall-clock): no es mensaje del usuario; no se registra ni se extrae.
        return {"estado": e, "evento": "silencio"}
    if msg:
        mem.anadir_mensaje(e, "user", msg)
        if e.fase_actual != "cocina_activa":
            crudo = _cli().chat(
                PROMPT_EXTRACTOR,
                f"Estado actual: {e.a_json()}\nUltimo mensaje: {msg}",
                tag="extractor",
                json_mode=True,
            )
            e = mem.aplicar_updates(e, _parsear_json(crudo))
        else:
            # En cocina activa capturamos el estado del usuario (F4) y sellamos la hora real.
            e = _capturar_estado_usuario(e, msg)
            e.estado_cocina.ultima_interaccion = ahora_iso()
        # RAG estructurado por turno: materializa contexto recuperado + fuentes en el estado (idea YesChef).
        try:
            e.retrieval_context = kb.recuperar_estructurado(
                plato=e.servicio.plato_deseado, mensaje=msg, tecnica=msg,
                nivel=e.usuario.nivel_cocina, criticidad=e.estado_cocina.criticidad_paso,
                ingredientes_faltantes=e.ingredientes.faltantes,
            )
        except Exception:
            pass
    return {"estado": e, "evento": ""}


def _capturar_estado_usuario(e: ChefState, msg: str) -> ChefState:
    bajo = msg.lower()
    if any(t in bajo for t in ["manos llenas", "manos ocupadas", "no puedo escribir", "manos sucias"]):
        e.usuario.estado_actual.manos_ocupadas = True
        e.usuario.estado_actual.prefiere_respuestas_cortas = True
    if any(t in bajo for t in ["agobi", "estres", "nervios", "se me acumula", "rapido por favor"]):
        e.usuario.estado_actual.estres = "alto"
    return e


# --- Nodos pre-cocina ---------------------------------------------------------

def _faltantes_precocina(e: ChefState) -> list[str]:
    faltan = []
    if not e.servicio.plato_deseado:
        faltan.append("que plato quiere cocinar")
    if e.servicio.personas is None:
        faltan.append("para cuantas personas")
    if not e.usuario.nivel_cocina:
        faltan.append("su nivel de cocina")
    if not (e.cocina_disponible.fuentes_calor or e.cocina_disponible.electrodomesticos or e.cocina_disponible.utensilios):
        faltan.append("que equipamiento tiene")
    # Los ingredientes en casa NO bloquean: la viabilidad (escala/equipo) se puede evaluar sin
    # la lista exacta, y el plato no viable (p. ej. Beef Wellington sin horno) no debe quedar
    # atascado pidiendo ingredientes.
    return faltan


def planificacion(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    faltan = _faltantes_precocina(e)
    if faltan:
        instr = (
            f"Aun falta saber: {faltan[0]}. Pidelo con UNA pregunta clara y amable. "
            "PERO si el usuario esta perdido, no sabe que cocinar o te dice que decidas tu ('lo que sea', "
            "'tu eliges', 'no se', 'y ahora que hago'), TOMA LA INICIATIVA: propon un plato sencillo y "
            "concreto acorde a lo que tenga, y avanza — no repreguntes lo mismo otra vez."
        )
    else:
        instr = "Ya tienes lo esencial. Resume en una linea y di que vas a evaluar si es viable con su cocina."
    return _responder(e, _conversar(e, instr))


def evaluacion_viabilidad(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    ctx = kb.recuperar_contexto(
        plato=e.servicio.plato_deseado, ingredientes_faltantes=e.ingredientes.faltantes
    )
    out = _parsear_json(
        _cli().chat(PROMPT_VIABILIDAD, f"{_resumen(e)}\n{ctx}", tag="viabilidad", json_mode=True)
    )
    if out:
        campos = {k: out[k] for k in ("estado", "motivos", "riesgos", "decision", "propuesta") if k in out}
        e = mem.aplicar_updates(e, {"viabilidad": campos})
    propuesta = e.viabilidad.propuesta
    instr = (
        f"Comunica el veredicto de viabilidad: {e.viabilidad.estado}. "
        + (f"No es viable tal cual; propon con tacto esta alternativa ejecutable: {propuesta}." if propuesta else "Es ejecutable; explica brevemente por que.")
    )
    return _responder(e, _conversar(e, instr))


def plan_provisional(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    ctx = kb.recuperar_contexto(plato=e.servicio.plato_deseado, tecnica=e.servicio.plato_deseado)
    out = _parsear_json(_cli().chat(PROMPT_PLAN, f"{_resumen(e)}\n{ctx}", tag="plan", json_mode=True))
    pasos = out.get("pasos") or []
    if pasos:
        e.plan_actual.receta_nombre = out.get("receta_nombre") or e.servicio.plato_deseado
        e.plan_actual.complejidad_global = out.get("complejidad_global")
        e.plan_actual.estrategia_ejecucion = out.get("estrategia_ejecucion")
        esp = out.get("ingredientes_esperados") or out.get("esperados")
        if esp:
            e.ingredientes.esperados = esp  # lista informativa con cantidades (no bloquea el flujo)
        pasos_obj = []
        for i, p in enumerate(pasos):
            try:
                pasos_obj.append(Paso(**_norm_paso(p, i + 1)))
            except Exception:
                continue  # robustez: un paso malformado no tumba el plan entero
        e.plan_actual.pasos = pasos_obj
        e.estado_cocina.pasos_pendientes = [p.id for p in e.plan_actual.pasos]
        mem.secuenciar_por_capacidad(e)  # F5: secuenciar si la cocina no soporta paralelismo
        mem.registrar_cambio(
            e,
            fase=e.fase_actual,
            cambio="Plan provisional generado",
            motivo="planificacion inicial",
            impacto=f"{len(e.plan_actual.pasos)} pasos",
        )
    return _responder(e, _conversar(
        e,
        "Presenta el plan de forma clara y motivadora (no hace falta listar los 8 pasos; da la idea y los "
        "pasos clave). Si faltan ingredientes (mira ingredientes.faltantes), dilo y propon ir al mercado 🛒 "
        "ofreciendole la lista de la compra. Si ya tiene todo, propon ponerse el delantal cuando quiera.",
    ))


def mercado(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    e.mercado.necesita_ir = True
    e.fase_actual = "mercado"  # fase de COMPRAS visible
    if e.mercado.estado == "no_iniciado":
        e.mercado.estado = "en_curso"
    msg = _ultimo_usuario(e).lower()
    # Sustitucion guiada por la KB cuando el usuario no encuentra algo.
    for ing in list(e.ingredientes.faltantes):
        if ing.lower() in msg and any(t in msg for t in ["no encontr", "no hay", "no habia", "agotad", "no tienen", "caro"]):
            sus = kb.buscar_sustitutos(ing)
            if sus and sus.get("sustituible") is not False and sus.get("sustitutos"):
                elegido = sus["sustitutos"][0]
                e.mercado.no_encontrado.append(ing)
                e.mercado.sustituciones.append({"de": ing, "a": elegido, "rol": sus.get("rol")})
                e.mercado.comprado.append(elegido)
                if ing in e.ingredientes.faltantes:
                    e.ingredientes.faltantes.remove(ing)
                mem.registrar_cambio(
                    e,
                    fase="mercado",
                    cambio=f"{ing} sustituido por {elegido}",
                    motivo=f"no se encontro {ing} en el mercado",
                    impacto=sus.get("impacto_si_falta", ""),
                    invalida=True,
                    bloqueantes=["viabilidad_no_reevaluada"],
                )
    # Confirmar finales = en_casa + comprado.
    e.ingredientes.confirmados_finales = list(dict.fromkeys(e.ingredientes.en_casa + e.mercado.comprado))
    ctx = kb.recuperar_contexto(ingredientes_faltantes=e.ingredientes.faltantes)
    instr = (
        "Estamos en la fase de COMPRAS 🛒. Ayuda con la compra: si hubo una sustitucion, dila y su impacto "
        "en una linea; si ya tiene todo, dilo. Recuerdale con naturalidad que te avise cuando vuelva A CASA "
        "para ponerse el delantal y empezar a cocinar."
    )
    return _responder(e, _conversar(e, f"{instr}\n{ctx}"))


def confirmacion_final(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    # Asegurar finales en la ruta sin mercado.
    if not e.ingredientes.confirmados_finales and not e.mercado.necesita_ir:
        e.ingredientes.confirmados_finales = list(e.ingredientes.en_casa)
    cumplidas, bloqueantes = [], []
    for nombre, cond in CONDICIONES_HANDOFF:
        (cumplidas if cond(e) else bloqueantes).append(nombre)
    e.handoff.condiciones_cumplidas = cumplidas
    e.handoff.bloqueantes = bloqueantes
    if bloqueantes:
        instr = f"Aun faltan estas confirmaciones antes del delantal: {bloqueantes}. Pidelas brevemente."
    else:
        instr = "Todo confirmado. Resume el cierre pre-cocina y pregunta si esta listo para ponerse el delantal."
    return _responder(e, _conversar(e, instr))


def handoff(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    if not e.ingredientes.confirmados_finales:
        e.ingredientes.confirmados_finales = list(dict.fromkeys(e.ingredientes.en_casa + e.mercado.comprado))
    cumplidas, bloqueantes = [], []
    for nombre, cond in CONDICIONES_HANDOFF:
        (cumplidas if cond(e) else bloqueantes).append(nombre)
    e.handoff.condiciones_cumplidas = cumplidas
    e.handoff.bloqueantes = bloqueantes
    if bloqueantes:
        return _responder(e, _conversar(e, f"Aun falta cerrar esto antes del delantal: {bloqueantes}. Pidele con calidez lo que falte y dile que en cuanto lo tengamos nos ponemos el delantal."))
    # ¿El usuario esta listo para cocinar AHORA, o lo hara luego? (clasificacion por LLM, no keywords)
    if not _usuario_listo_ahora(e):
        return _responder(e, _conversar(
            e,
            "El plan ya esta listo, pero el usuario AUN NO esta para cocinar ahora mismo (sigue fuera, en el "
            "super, o lo hara luego). NO empieces a cocinar ni des ningun paso. Confirmale con calidez que esta "
            "todo listo, que aqui le esperas, y pidele que te avise cuando este EN CASA para ponerse el delantal.",
        ))
    # Cruzar el delantal: snapshot, cambio de fase y de modelo. Es un MOMENTO deliberado.
    snap = _parsear_json(_cli().chat(PROMPT_SNAPSHOT, _resumen(e), tag="snapshot", json_mode=True))
    e.handoff.snapshot_delantal = snap or {"resumen": e.plan_actual.receta_nombre}
    e.handoff.ready_to_cook = True
    e.fase_actual = "cocina_activa"
    e.runtime.modelo_actual = "strong_realtime"
    e.runtime.modo_operacion = "cocina_activa"
    if e.plan_actual.pasos and e.estado_cocina.paso_actual_id is None:
        primero = e.plan_actual.pasos[0]
        e.estado_cocina.paso_actual_id = primero.id
        if primero.id not in e.estado_cocina.pasos_pendientes:
            e.estado_cocina.pasos_pendientes.insert(0, primero.id)
        mem.derivar_silencio(e, primero)
    mem.registrar_evento_cocina(e, evento="handoff", detalle="Delantal puesto; empieza la cocina activa.", resultado="cocina_activa")
    return _responder(e, _conversar(
        e,
        "¡Es el momento del delantal! Anuncialo con energia ('🔔 ¡Delantal puesto! Cambiamos a modo cocina') "
        f"y arranca el PRIMER paso de forma clara y motivadora. {_paso_detalle(_paso_actual(e))}",
        modo="cocina_activa",
    ))


# --- Nodos cocina activa ------------------------------------------------------

def _paso_actual(e: ChefState) -> Paso | None:
    pid = e.estado_cocina.paso_actual_id
    for p in e.plan_actual.pasos:
        if p.id == pid:
            return p
    return None


def _paso_detalle(p: Paso | None) -> str:
    """Texto del paso del plan para ANCLAR la guia de cocina (que no improvise otra receta)."""
    if p is None:
        return ""
    return (
        f"PASO ACTUAL DEL PLAN (síguelo; NO inventes otra receta ni cambies el método): "
        f"#{p.id} '{p.nombre}' — {p.descripcion} Riesgos: {p.riesgos}. Señales de éxito: {p.indicadores_exito}."
    )


def acompanamiento(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    p = _paso_actual(e)
    if p is None and e.estado_cocina.pasos_pendientes:
        e.estado_cocina.paso_actual_id = e.estado_cocina.pasos_pendientes[0]
        p = _paso_actual(e)
    if p is None:
        return _responder(e, _conversar(e, "No hay paso activo; pregunta si quieren cerrar.", modo="cocina_activa"))
    mem.derivar_silencio(e, p)
    return _responder(e, _conversar(e, f"Guia al usuario en este paso, sin inventar. {_paso_detalle(p)}", modo="cocina_activa"))


def explicacion_adaptada(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    p = _paso_actual(e)
    tec = kb.buscar_tecnica(p.nombre) if p else None
    ctx = ""
    if tec:
        nivel = e.usuario.nivel_cocina or "intermedio"
        ctx = tec.get("explicacion_principiante" if nivel == "principiante" else "explicacion_avanzado", "")
    return _responder(e, _conversar(e, f"Explica la duda tecnica adaptada al nivel. Pista de tecnica: {ctx}", modo="cocina_activa"))


def siguiente_paso(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    p = _paso_actual(e)
    if p is not None:
        if p.requiere_confirmacion_usuario and not _confirma(_ultimo_usuario(e)):
            return _responder(e, _conversar(e, f"El paso '{p.nombre}' necesita tu confirmacion explicita antes de avanzar.", modo="cocina_activa"))
        p.estado = "completado"
        if p.id not in e.estado_cocina.pasos_completados:
            e.estado_cocina.pasos_completados.append(p.id)
        if p.id in e.estado_cocina.pasos_pendientes:
            e.estado_cocina.pasos_pendientes.remove(p.id)
        mem.registrar_evento_cocina(e, evento="paso_completado", detalle=p.nombre, paso_id=p.id, resultado="ok")
    if e.estado_cocina.pasos_pendientes:
        e.estado_cocina.paso_actual_id = e.estado_cocina.pasos_pendientes[0]
        mem.derivar_silencio(e, _paso_actual(e))
        sig = _paso_actual(e)
        return _responder(e, _conversar(e, f"Confirma que el paso anterior esta hecho y arranca el siguiente, sin inventar. {_paso_detalle(sig)}", modo="cocina_activa"))
    e.estado_cocina.paso_actual_id = None
    e.estado_cocina.criticidad_paso = None  # sin paso activo: el reloj no debe vigilar
    e.estado_cocina.silencio_permitido_segundos = None
    return _responder(e, _conversar(e, "Era el ultimo paso. Felicita y propon cerrar.", modo="cocina_activa"))


def esperar(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    return _responder(e, _conversar(e, "Paso de baja atencion: dile que esta bien esperar y que avise cuando termine.", modo="cocina_activa"))


def checkin_activo(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    p = _paso_actual(e)
    riesgos = p.riesgos if p else []
    return _responder(e, _conversar(e, f"Paso critico: haz un check-in proactivo y breve preguntando el estado. Riesgos a vigilar: {riesgos}.", modo="cocina_activa"))


def rescate_culinario(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    p = _paso_actual(e)
    incidente = _ultimo_usuario(e)
    mem.registrar_cambio(
        e,
        fase="cocina_activa",
        cambio=f"Rescate: {incidente[:60]}",
        motivo="incidente durante la coccion",
        impacto="ajuste de paso",
        durante_cocina=True,
    )
    riesgos = p.riesgos if p else []
    return _responder(e, _conversar(e, f"Da instrucciones CORTAS de rescate para el incidente reportado. Riesgos del paso: {riesgos}.", modo="cocina_activa"))


def adaptacion_durante_cocina(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    mem.registrar_cambio(
        e,
        fase="cocina_activa",
        cambio=f"Adaptacion en cocina: {_ultimo_usuario(e)[:60]}",
        motivo="falta ingrediente o cambio de tecnica/orden",
        impacto="plan adaptado",
        durante_cocina=True,
    )
    return _responder(e, _conversar(e, "Adapta el plan (ingrediente/tecnica/orden) y explica el cambio en una linea.", modo="cocina_activa"))


def punto_no_retorno(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    return _responder(e, _conversar(e, "Es un punto de no retorno: explica que es irreversible y pide confirmacion explicita antes de continuar.", modo="cocina_activa"))


def confirmacion_critica(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    confirmado = _confirma(_ultimo_usuario(e))
    if confirmado:
        mem.registrar_evento_cocina(e, evento="confirmacion_critica", detalle="usuario confirmo", resultado="procede")
        return _responder(e, _conversar(e, "Confirmacion recibida; continua con seguridad y vuelve a la guia del paso.", modo="cocina_activa"))
    return _responder(e, _conversar(e, "No avances: pide una respuesta explicita de si/no antes de continuar.", modo="cocina_activa"))


def cierre(state: dict[str, Any]) -> dict[str, Any]:
    e: ChefState = state["estado"]
    insiste = bool(re.search(
        r"(ya\s+est[aá]|termin[eé]|listo el plato|plato\s+(esta|est[aá])\s+listo|ya\s+cocin|acab[eé]|ya\s+termin)",
        _ultimo_usuario(e), re.IGNORECASE,
    ))
    if e.estado_cocina.pasos_pendientes and not insiste:
        n = len(e.estado_cocina.pasos_pendientes)
        return _responder(e, _conversar(e, f"Aun quedan {n} pasos del plan; confirma si ya los hiciste o seguimos paso a paso.", modo="cocina_activa"))
    # El usuario confirma que termino: cerrar marcando lo pendiente como completado.
    for pid in list(e.estado_cocina.pasos_pendientes):
        if pid not in e.estado_cocina.pasos_completados:
            e.estado_cocina.pasos_completados.append(pid)
    e.estado_cocina.pasos_pendientes = []
    for p in e.plan_actual.pasos:
        p.estado = "completado"
    mem.registrar_evento_cocina(e, evento="cierre", detalle="plato terminado", resultado="fin")
    cambios = [c.get("cambio") for c in e.change_log]
    return _responder(e, _conversar(e, f"Cierra con calidez: resume el plato terminado, los cambios hechos ({cambios}), 1-2 consejos finales y una mejora para la proxima vez.", modo="cocina_activa"))


# --- Consulta general de cocina ("GPT para cocina") ---------------------------

def consulta_general(state: dict[str, Any]) -> dict[str, Any]:
    """Responde cualquier pregunta culinaria libre (info, historia, maridajes, sugerencias).

    Disponible en cualquier fase. Usa hechos de la base de conocimiento si encajan, y por lo
    demas el conocimiento general del modelo. No fuerza volver al flujo de planificacion.
    """
    e: ChefState = state["estado"]
    pregunta = _ultimo_usuario(e)
    ctx = kb.recuperar_contexto(plato=e.servicio.plato_deseado, tecnica=pregunta)
    modo = "cocina_activa" if e.fase_actual == "cocina_activa" else "pre_cocina"
    nivel = e.usuario.nivel_cocina or "intermedio"
    plan = f" Plato/plan en curso: {e.servicio.plato_deseado}." if e.servicio.plato_deseado else ""
    user = f"Nivel del usuario: {nivel}.{plan}\nPregunta: \"{pregunta}\"\n{ctx}"
    return _responder(e, _cli().chat(PROMPT_QA, user, modo=modo, tag="qa"))
