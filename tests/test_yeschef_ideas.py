"""Tests de las ideas adoptadas de la version YesChef de Pablo.

Cubren: overrides deterministas de routing + guard anti-retroceso (cluster 1), `esperados` (2),
RAG estructurado con fuentes (3), memoria persistida entre sesiones (4) y simulaciones de
conversacion de extremo a extremo que comprueban que la maquina de estados AVANZA y no se atasca (5).
"""

import os

os.environ.setdefault("LLM_PROVIDER", "mock")

from chefgraph import knowledge as kb
from chefgraph import memory_store as ms
from chefgraph import nodes, routers
from chefgraph.graph import ChefGraph
from chefgraph.state import nuevo_estado


def _estado_basico():
    e = nuevo_estado()
    e.servicio.plato_deseado = "pasta"
    e.servicio.personas = 2
    e.usuario.nivel_cocina = "principiante"
    e.cocina_disponible.fuentes_calor = ["hornilla"]
    return e


# --- Cluster 1: overrides deterministas de routing -----------------------------

def test_override_pre_faltan_basicos():
    assert routers._override_pre(nuevo_estado(), "quiero cocinar hoy") == ("planificacion", "override_faltan_basicos")


def test_override_pre_viabilidad_y_plan():
    e = _estado_basico()
    assert routers._override_pre(e, "vale, sigamos") == ("evaluacion_viabilidad", "override_viabilidad")
    e.viabilidad.estado = "viable"
    assert routers._override_pre(e, "vale") == ("plan_provisional", "override_plan")


def test_override_pre_mercado():
    e = _estado_basico()
    e.ingredientes.faltantes = ["chorizo"]
    assert routers._override_pre(e, "no encontré el chorizo en el super") == ("mercado", "override_mercado")


def test_override_pre_bail_consulta_y_listo():
    e = _estado_basico()
    assert routers._override_pre(e, "dame 5 platos italianos") is None       # consulta general -> LLM
    assert routers._override_pre(e, "me pongo el delantal, empecemos") is None  # listo -> LLM (clasificador)


def test_router_activa_override_error_a_rescate():
    e = _estado_basico()
    e.fase_actual = "cocina_activa"
    e.messages = [{"role": "user", "content": "uy se me quemó el ajo!"}]
    out = routers.router_activa({"estado": e, "evento": ""})
    assert out["next"] == "rescate_culinario"
    assert e.runtime.ruta_modo == "override_rescate"


# --- Cluster 2: esperados ------------------------------------------------------

def test_esperados_se_pueblan_en_plan():
    out = nodes.plan_provisional({"estado": _estado_basico()})["estado"]
    assert out.plan_actual.pasos
    assert out.ingredientes.esperados and out.ingredientes.esperados[0].get("nombre")


# --- Cluster 3: RAG estructurado ----------------------------------------------

def test_retrieval_estructurado_rankea_y_fuentes():
    r = kb.recuperar_estructurado(plato="filete", mensaje="sellar la carne sin quemar", nivel="principiante")
    assert "techniques.json" in r["sources"]
    assert "sellar carne" in [t.get("tecnica") for t in r["tecnicas"]]
    assert r["tecnicas"][0]["_score"] >= r["tecnicas"][-1]["_score"]  # ordenado por relevancia


def test_ingesta_materializa_retrieval_context():
    cg = ChefGraph()
    cg.turno("quiero sellar un filete para 2, tengo sarten")
    assert cg.snapshot_ui()["retrieval"]["sources"]  # recuperado una vez por turno y materializado


# --- Cluster 4: memoria persistida entre sesiones ------------------------------

def test_memoria_persiste_y_sesion_gana(tmp_path):
    path = tmp_path / "mem.local.json"
    e = _estado_basico()
    e.mercado.sustituciones = [{"de": "chorizo", "a": "panceta", "rol": "graso"}]
    e.cooking_log = [{"turno": 1, "evento": "cambio_plan", "detalle": "Rescate: ajo quemado", "paso_id": 1, "resultado": "ajuste"}]
    ms.guardar(path, ms.extraer(e, ms.cargar(path)))
    m = ms.cargar(path)
    assert m["perfil"]["nivel_cocina"] == "principiante"
    assert any(s["de"] == "chorizo" for s in m["sustituciones_ok"])
    assert m["incidentes"]
    assert ms.aplicar(nuevo_estado(), m).usuario.nivel_cocina == "principiante"  # default
    e3 = nuevo_estado()
    e3.usuario.nivel_cocina = "avanzado"
    assert ms.aplicar(e3, m).usuario.nivel_cocina == "avanzado"  # la sesion gana


def test_memoria_carga_corrupta_no_rompe(tmp_path):
    path = tmp_path / "bad.local.json"
    path.write_text("{ esto no es json valido", encoding="utf-8")
    assert ms.cargar(path)["version"] == 1  # no lanza, devuelve esquema vacio


# --- Cluster 5: simulaciones de conversacion (anti-stuck) ----------------------

def test_sim_conversacion_no_crashea_y_responde():
    cg = ChefGraph()
    guion = [
        "quiero hacer pasta con tomate para 2, soy principiante, tengo hornilla y sarten",
        "tengo pasta y tomate en casa",
        "generame el plan",
        "vale",
    ]
    for msg in guion:
        resp = cg.turno(msg)
        assert isinstance(resp, str) and resp.strip(), f"respuesta vacia para: {msg}"
    assert len(cg.estado.messages) >= len(guion)


def test_sim_cocina_avanza_no_se_atasca():
    cg = ChefGraph()
    cg.iniciar_demo_cocina()  # cocina_activa, 1 paso critico
    assert cg.estado.estado_cocina.paso_actual_id == 1
    cg.turno("listo")  # completa el paso
    assert 1 in cg.estado.estado_cocina.pasos_completados  # el estado AVANZA
