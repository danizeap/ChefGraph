"""Tests del enrutamiento inferido por LLM (capacidad llm-routing, requisito T2)."""

from chefgraph import routers
from chefgraph.graph import MANEJADORES
from chefgraph.state import nuevo_estado


def test_router_pre_devuelve_nodo_valido():
    e = nuevo_estado()
    e.messages = [{"role": "user", "content": "quiero hacer pasta para 2"}]
    out = routers.router_pre({"estado": e})
    assert out["next"] in MANEJADORES


def test_router_activa_devuelve_nodo_valido():
    e = nuevo_estado()
    e.fase_actual = "cocina_activa"
    e.messages = [{"role": "user", "content": "que hago ahora?"}]
    out = routers.router_activa({"estado": e})
    assert out["next"] in MANEJADORES


def test_router_fallback_fuera_de_vocabulario():
    # Una decision fuera de vocabulario cae en una rama segura, no rompe el grafo.
    assert routers.MAPA_PRE.get("inexistente", routers.FALLBACK_PRE) == routers.FALLBACK_PRE
    assert routers.MAPA_ACTIVA.get("inexistente", routers.FALLBACK_ACTIVA) == routers.FALLBACK_ACTIVA
    assert routers.FALLBACK_PRE in MANEJADORES
    assert routers.FALLBACK_ACTIVA in MANEJADORES
