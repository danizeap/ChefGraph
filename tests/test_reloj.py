"""Tests del silencio wall-clock (capacidad wall-clock-silence, Niveles 1-3)."""

import os
import time

from chefgraph import nodes
from chefgraph.clock import RelojSesion
from chefgraph.routers import router_activa
from chefgraph.silence import SILENCIO_DEFECTO_SEG, debe_disparar, ventana_efectiva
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

    def snapshot_silencio(self) -> dict:
        e = self.estado
        return {
            "fase": e.fase_actual,
            "ventana": e.estado_cocina.silencio_permitido_segundos,
            "critico": (e.estado_cocina.criticidad_paso or "").lower() == "alta",
            "paso_id": e.estado_cocina.paso_actual_id,
        }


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
        bienvenida = ws.receive_json()
        assert bienvenida["tipo"] == "chef"  # mensaje de bienvenida (WELCOME)
        hint = ws.receive_json()
        assert hint["tipo"] == "sistema"  # pista del 'demo'
        ws.send_text("hola, quiero hacer pasta para 2")
        resp = ws.receive_json()
        assert resp["tipo"] == "chef"
        assert resp["texto"]


def test_debe_disparar_ventana_ausente_critico_usa_defecto():
    # paso critico SIN ventana -> se vigila con el defecto seguro (no queda sin supervision)
    assert debe_disparar(fase="cocina_activa", ventana=None, critico=True, elapsed=SILENCIO_DEFECTO_SEG, disparos=0)
    assert not debe_disparar(fase="cocina_activa", ventana=None, critico=True, elapsed=1, disparos=0)
    assert ventana_efectiva(None, True) == SILENCIO_DEFECTO_SEG
    assert ventana_efectiva(10, False) is None


def test_debe_disparar_simple_y_fuera_de_cocina_nunca():
    assert not debe_disparar(fase="cocina_activa", ventana=10, critico=False, elapsed=999, disparos=0)
    assert not debe_disparar(fase="pre_cocina", ventana=10, critico=True, elapsed=999, disparos=0)


def test_debe_disparar_freno_por_paso():
    assert debe_disparar(fase="cocina_activa", ventana=1, critico=True, elapsed=999, disparos=2, max_checkins=3)
    assert not debe_disparar(fase="cocina_activa", ventana=1, critico=True, elapsed=999, disparos=3, max_checkins=3)


def test_reloj_freno_no_insiste_sin_fin():
    fake = _FakeCG("alta")
    fired: list[str] = []
    r = RelojSesion(fake, on_checkin=fired.append, intervalo=0.2, max_checkins=2)
    r.iniciar()
    time.sleep(3.5)
    r.detener()
    assert 0 < len(fired) <= 2  # dispara, pero con freno nunca mas que max_checkins


def test_iniciar_demo_cocina():
    from chefgraph.graph import ChefGraph

    cg = ChefGraph()
    msg = cg.iniciar_demo_cocina()
    assert cg.estado.fase_actual == "cocina_activa"
    snap = cg.snapshot_silencio()
    assert snap["critico"] is True
    assert snap["ventana"] == 5
    assert "demo" in msg.lower()
