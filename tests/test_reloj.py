"""Tests del silencio wall-clock (capacidad wall-clock-silence, Niveles 1-3)."""

import os
import time

from chefgraph import nodes
from chefgraph.clock import RelojSesion
from chefgraph.routers import router_activa
from chefgraph.state import EVENTO_SILENCIO, Paso, nuevo_estado


def _estado_activo(criticidad: str) -> "object":
    e = nuevo_estado()
    e.fase_actual = "cocina_activa"
    e.plan_actual.pasos = [Paso(id=1, nombre="Sellar", criticidad=criticidad, check_in_segundos=90)]
    e.estado_cocina.paso_actual_id = 1
    e.estado_cocina.criticidad_paso = criticidad
    return e


def test_evento_silencio_paso_critico_checkin():
    e = _estado_activo("alta")
    assert router_activa({"estado": e, "evento": "silencio"})["next"] == "checkin_activo"


def test_evento_silencio_paso_simple_esperar():
    e = _estado_activo("baja")
    assert router_activa({"estado": e, "evento": "silencio"})["next"] == "esperar"


def test_ingesta_silencio_no_registra_mensaje():
    e = _estado_activo("alta")
    n0 = len(e.messages)
    out = nodes.ingesta({"estado": e, "mensaje": EVENTO_SILENCIO})
    assert out.get("evento") == "silencio"
    assert len(out["estado"].messages) == n0  # el evento de reloj NO es un mensaje del usuario


class _FakeCG:
    """Doble de ChefGraph para probar el reloj sin LLM ni hilos del grafo real."""

    def __init__(self, criticidad: str) -> None:
        self.estado = _estado_activo(criticidad)
        self.estado.estado_cocina.silencio_permitido_segundos = 1
        self.llamadas: list[str] = []

    def turno(self, mensaje: str) -> str:
        self.llamadas.append(mensaje)
        return "¿cómo va el sellado?"


def test_reloj_dispara_en_paso_critico():
    fake = _FakeCG("alta")
    fired: list[str] = []
    r = RelojSesion(fake, on_checkin=fired.append, intervalo=0.2)
    r.iniciar()
    time.sleep(1.6)
    r.detener()
    assert fired, "el reloj debe disparar un check-in en un paso critico"
    assert fake.llamadas and fake.llamadas[0] == EVENTO_SILENCIO


def test_reloj_no_molesta_en_paso_simple():
    fake = _FakeCG("baja")
    fired: list[str] = []
    r = RelojSesion(fake, on_checkin=fired.append, intervalo=0.2)
    r.iniciar()
    time.sleep(1.2)
    r.detener()
    assert not fired, "en un paso simple el reloj debe dejar en paz al usuario"


def test_server_websocket_responde():
    os.environ["LLM_PROVIDER"] = "mock"
    from fastapi.testclient import TestClient

    import server

    with TestClient(server.app).websocket_connect("/ws") as ws:
        sistema = ws.receive_json()
        assert sistema["tipo"] == "sistema"
        ws.send_text("hola, quiero hacer pasta para 2")
        resp = ws.receive_json()
        assert resp["tipo"] == "chef"
        assert resp["texto"]
