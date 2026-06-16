"""Ensamblaje del grafo LangGraph (capacidad graph-structure).

Topologia por turno:

    START -> ingesta -> [router_pre | router_activa] -> <nodo manejador> -> END

- `ingesta` registra el mensaje y extrae estado.
- una arista condicional elige el router segun la fase (pre-cocina vs cocina-activa).
- cada router es un nodo LLM que decide el siguiente nodo (T2: enrutamiento inferido por
  LLM) y deja la decision en `state['next']`.
- una segunda arista condicional dirige al nodo manejador elegido.

Resultado: muchos mas de 4 nodos y varias aristas condicionales (T3).
"""

from __future__ import annotations

import threading
from typing import Any, Optional, TypedDict

from langgraph.graph import END, StateGraph

from . import nodes
from .routers import router_activa, router_pre
from .state import ChefState, Paso

# Nodos manejadores: nombre -> funcion.
MANEJADORES = {
    # pre-cocina
    "planificacion": nodes.planificacion,
    "evaluacion_viabilidad": nodes.evaluacion_viabilidad,
    "plan_provisional": nodes.plan_provisional,
    "mercado": nodes.mercado,
    "confirmacion_final": nodes.confirmacion_final,
    "handoff": nodes.handoff,
    # cocina activa
    "acompanamiento": nodes.acompanamiento,
    "explicacion_adaptada": nodes.explicacion_adaptada,
    "siguiente_paso": nodes.siguiente_paso,
    "esperar": nodes.esperar,
    "checkin_activo": nodes.checkin_activo,
    "rescate_culinario": nodes.rescate_culinario,
    "adaptacion_durante_cocina": nodes.adaptacion_durante_cocina,
    "punto_no_retorno": nodes.punto_no_retorno,
    "confirmacion_critica": nodes.confirmacion_critica,
    "cierre": nodes.cierre,
    "consulta_general": nodes.consulta_general,
}


class GraphState(TypedDict, total=False):
    estado: ChefState
    mensaje: str
    respuesta: str
    next: str
    evento: str


def _elegir_router(state: GraphState) -> str:
    return "router_activa" if state["estado"].fase_actual == "cocina_activa" else "router_pre"


def _siguiente(state: GraphState) -> str:
    return state.get("next") or "planificacion"


def construir_grafo():
    """Construye y compila el grafo de ChefGraph."""
    b = StateGraph(GraphState)
    b.add_node("ingesta", nodes.ingesta)
    b.add_node("router_pre", router_pre)
    b.add_node("router_activa", router_activa)
    for nombre, fn in MANEJADORES.items():
        b.add_node(nombre, fn)

    b.set_entry_point("ingesta")
    b.add_conditional_edges(
        "ingesta", _elegir_router, {"router_pre": "router_pre", "router_activa": "router_activa"}
    )
    b.add_conditional_edges("router_pre", _siguiente, {n: n for n in MANEJADORES})
    b.add_conditional_edges("router_activa", _siguiente, {n: n for n in MANEJADORES})
    for nombre in MANEJADORES:
        b.add_edge(nombre, END)
    return b.compile()


def contar_estructura(grafo) -> dict[str, int]:
    """Cuenta nodos y aristas condicionales del grafo compilado (para tests T3)."""
    g = grafo.get_graph()
    nodos = [n for n in g.nodes if n not in ("__start__", "__end__")]
    condicionales = sum(1 for e in g.edges if getattr(e, "conditional", False))
    return {"nodos": len(nodos), "aristas_condicionales": condicionales}


class ChefGraph:
    """Envoltorio conversacional: mantiene el estado vivo entre turnos."""

    def __init__(self, estado: Optional[ChefState] = None) -> None:
        from .state import nuevo_estado

        self.grafo = construir_grafo()
        self.estado: ChefState = estado or nuevo_estado()
        self._lock = threading.Lock()

    def turno(self, mensaje: str) -> str:
        """Procesa un mensaje (o un evento de reloj) y devuelve la respuesta de ChefGraph.

        Protegido con un lock: el reloj de fondo y la entrada del usuario pueden invocar a la vez.
        """
        with self._lock:
            salida: dict[str, Any] = self.grafo.invoke({"estado": self.estado, "mensaje": mensaje})
            self.estado = salida["estado"]
            return salida.get("respuesta", "")

    def snapshot_silencio(self) -> dict[str, Any]:
        """Lectura ATOMICA (bajo lock) de lo que el reloj necesita, coherente con turno().

        Evita que un driver decida sobre un estado a medio reasignar (race de lectura).
        """
        with self._lock:
            e = self.estado
            return {
                "fase": e.fase_actual,
                "ventana": e.estado_cocina.silencio_permitido_segundos,
                "critico": (e.estado_cocina.criticidad_paso or "").lower() == "alta",
                "paso_id": e.estado_cocina.paso_actual_id,
            }

    def snapshot_ui(self) -> dict[str, Any]:
        """Vista JSON-serializable del estado vivo para la UI web (lectura ATOMICA bajo lock).

        Permite que el navegador pinte el plan vivo (fase, usuario, pasos, ingredientes,
        sustituciones) en paralelo al chat, sin exponer el modelo Pydantic ni romper si el
        reloj de fondo esta mutando el estado a la vez.
        """
        with self._lock:
            e = self.estado
            return {
                "fase": e.fase_actual,
                "ruta": {
                    "nodo": e.runtime.ruta_nodo,
                    "modo": e.runtime.ruta_modo,
                    "razon": e.runtime.ruta_razon,
                },
                "retrieval": {
                    "sources": list((e.retrieval_context or {}).get("sources", [])),
                    "filtros": dict((e.retrieval_context or {}).get("filtros", {})),
                },
                "usuario": {
                    "nivel": e.usuario.nivel_cocina,
                    "rol": e.usuario.rol_agente,
                    "estres": e.usuario.estado_actual.estres,
                    "manos_ocupadas": e.usuario.estado_actual.manos_ocupadas,
                    "respuestas_cortas": e.usuario.estado_actual.prefiere_respuestas_cortas,
                },
                "servicio": {
                    "plato": e.servicio.plato_deseado,
                    "personas": e.servicio.personas,
                    "tiempo": e.servicio.tiempo_disponible_min,
                    "restricciones": list(e.servicio.restricciones),
                },
                "plan": {
                    "receta": e.plan_actual.receta_nombre,
                    "complejidad": e.plan_actual.complejidad_global,
                    "paso_actual": e.estado_cocina.paso_actual_id,
                    "pasos": [
                        {
                            "id": p.id,
                            "nombre": p.nombre,
                            "estado": p.estado,
                            "criticidad": p.criticidad,
                            "tiempo": p.tiempo_estimado_min,
                        }
                        for p in e.plan_actual.pasos
                    ],
                },
                "ingredientes": {
                    "en_casa": list(e.ingredientes.en_casa),
                    "faltantes": list(e.ingredientes.faltantes),
                    "confirmados": list(e.ingredientes.confirmados_finales),
                    "esperados": [dict(x) for x in e.ingredientes.esperados],
                },
                "mercado": {
                    "comprado": list(e.mercado.comprado),
                    "sustituciones": [
                        {"de": s.get("de"), "a": s.get("a")} for s in e.mercado.sustituciones
                    ],
                },
            }

    def iniciar_demo_cocina(self) -> str:
        """Atajo de demo: deja la sesion en cocina activa, en un paso CRITICO con ventana corta,
        para ver el check-in automatico por silencio en ~5s sin pasar por toda la planificacion."""
        with self._lock:
            e = self.estado
            e.fase_actual = "cocina_activa"
            e.runtime.modelo_actual = "strong_realtime"
            e.runtime.modo_operacion = "cocina_activa"
            e.usuario.nivel_cocina = e.usuario.nivel_cocina or "intermedio"
            e.servicio.plato_deseado = "Filete a la sarten (demo)"
            e.plan_actual.receta_nombre = "Filete a la sarten (demo)"
            e.plan_actual.pasos = [
                Paso(
                    id=1, nombre="Sellar el filete",
                    descripcion="Sellar a fuego fuerte 2 min por lado sin moverlo.",
                    criticidad="alta", check_in_segundos=5,
                    riesgos=["quemado", "sobrecoccion"], indicadores_exito=["costra dorada"],
                )
            ]
            e.estado_cocina.paso_actual_id = 1
            e.estado_cocina.criticidad_paso = "alta"
            e.estado_cocina.silencio_permitido_segundos = 5
            e.estado_cocina.pasos_pendientes = [1]
            e.handoff.ready_to_cook = True
        return ("Modo demo: estás SELLANDO un filete (paso crítico, ventana 5s). "
                "Quédate en silencio y te haré un check-in automático en ~5 segundos.")
