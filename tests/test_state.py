"""Tests del estado vivo y los invariantes de memoria (capacidad state-model)."""

from chefgraph import memory as mem
from chefgraph.state import Paso, nuevo_estado


def test_estado_inicial():
    e = nuevo_estado()
    assert e.fase_actual == "pre_cocina"
    assert e.runtime.modelo_actual == "small_fast"
    assert e.runtime.modo_operacion == "pre_cocina"
    assert e.plan_actual.version == 1
    assert e.handoff.ready_to_cook is False
    assert e.usuario.estado_actual.manos_ocupadas is False
    assert e.usuario.estado_actual.prefiere_respuestas_cortas is False
    assert e.change_log == [] and e.cooking_log == [] and e.messages == []


def test_merge_anidado_y_punteado():
    e = nuevo_estado()
    e = mem.aplicar_updates(e, {"servicio": {"personas": 4, "restricciones": ["sin marisco"]}})
    e = mem.aplicar_updates(e, {"estado_cocina.criticidad_paso": "alta"})
    assert e.servicio.personas == 4
    assert "sin marisco" in e.servicio.restricciones
    assert e.estado_cocina.criticidad_paso == "alta"


def test_merge_invalido_conserva_estado():
    e = nuevo_estado()
    antes = e.servicio.personas
    e = mem.aplicar_updates(e, {"servicio": {"personas": "no-es-un-numero"}})
    assert e.servicio.personas == antes  # no rompe; conserva el estado valido


def test_invariante_versionado_T4():
    e = nuevo_estado()
    v0 = e.plan_actual.version
    e = mem.registrar_cambio(
        e, fase="mercado", cambio="chorizo -> panceta", motivo="no habia chorizo", invalida=True
    )
    assert e.plan_actual.version == v0 + 1
    assert len(e.change_log) == 1
    assert e.handoff.ready_to_cook is False
    assert e.handoff.bloqueantes  # se registro el bloqueante
    # T4: la decision es recuperable del change_log mas alla de la ventana de messages
    assert any("panceta" in c["cambio"] for c in e.change_log)


def test_silencio_derivado():
    e = nuevo_estado()
    e = mem.derivar_silencio(e, Paso(id=1, nombre="Sellar", check_in_segundos=90, criticidad="alta"))
    assert e.estado_cocina.silencio_permitido_segundos == 90
    assert e.estado_cocina.criticidad_paso == "alta"
    e = mem.derivar_silencio(e, Paso(id=2, nombre="X", criticidad="alta"))
    assert e.estado_cocina.silencio_permitido_segundos == 45  # respaldo seguro
