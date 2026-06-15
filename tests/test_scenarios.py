"""Tests de escenario y de cobertura de requisitos (T1, T3, F4, F6/F8, F10)."""

from chefgraph import knowledge as kb
from chefgraph import nodes
from chefgraph.graph import construir_grafo, contar_estructura
from chefgraph.state import Paso, nuevo_estado


def test_T3_estructura_grafo():
    est = contar_estructura(construir_grafo())
    assert est["nodos"] >= 4
    assert est["aristas_condicionales"] >= 1


def test_T1_rag_inyecta_hechos():
    ctx = kb.recuperar_contexto(ingredientes_faltantes=["chorizo"])
    assert "panceta" in ctx  # sustituto recuperado de la base de conocimiento
    assert kb.buscar_sustitutos("chorizo") is not None
    # hojaldre es esencial / no sustituible -> empuja a alternativa (Caso 2)
    assert "no sustituible" in kb.recuperar_contexto(ingredientes_faltantes=["hojaldre"])


def test_F4_captura_estado_usuario():
    e = nuevo_estado()
    e = nodes._capturar_estado_usuario(e, "espera que tengo las manos llenas")
    assert e.usuario.estado_actual.manos_ocupadas is True
    assert e.usuario.estado_actual.prefiere_respuestas_cortas is True


def test_F6_F8_no_avanza_sin_confirmacion():
    e = nuevo_estado()
    e.fase_actual = "cocina_activa"
    e.plan_actual.pasos = [
        Paso(id=1, nombre="Meter al horno", requiere_confirmacion_usuario=True, punto_no_retorno=True)
    ]
    e.estado_cocina.paso_actual_id = 1
    e.estado_cocina.pasos_pendientes = [1]
    # "siguiente" NO debe contar como confirmacion (antes casaba 'si' dentro de 'siguiente')
    e.messages = [{"role": "user", "content": "siguiente paso por favor"}]
    out = nodes.siguiente_paso({"estado": e})
    assert out["estado"].plan_actual.pasos[0].estado == "pendiente"


def test_F10_handoff_gate_y_cambio_de_modelo():
    e = nuevo_estado()
    e.servicio.plato_deseado = "pasta con tomate"
    e.servicio.personas = 2
    e.usuario.nivel_cocina = "principiante"
    e.cocina_disponible.fuentes_calor = ["hornilla"]
    e.ingredientes.confirmados_finales = ["pasta", "tomate"]
    e.viabilidad.estado = "viable"
    e.plan_actual.pasos = [Paso(id=1, nombre="Hervir pasta", check_in_segundos=300)]
    e.estado_cocina.pasos_pendientes = [1]
    e.messages = [{"role": "user", "content": "delantal puesto, estoy listo!"}]
    out = nodes.handoff({"estado": e})
    assert out["estado"].handoff.ready_to_cook is True
    assert out["estado"].fase_actual == "cocina_activa"
    assert out["estado"].runtime.modelo_actual == "strong_realtime"


def test_F10_handoff_bloqueado_si_falta_algo():
    e = nuevo_estado()
    e.servicio.plato_deseado = "pasta"  # falta casi todo lo demas
    e.messages = [{"role": "user", "content": "delantal puesto"}]
    out = nodes.handoff({"estado": e})
    assert out["estado"].handoff.ready_to_cook is False
    assert out["estado"].handoff.bloqueantes


def test_F5_secuenciar_por_capacidad():
    from chefgraph import memory as mem
    from chefgraph.state import Requiere

    e = nuevo_estado()
    e.cocina_disponible.fuentes_calor = ["hornilla"]  # una sola fuente de calor
    e.plan_actual.pasos = [
        Paso(id=1, nombre="Saltear A", puede_hacerse_en_paralelo=True, requiere=Requiere(fuente_calor="hornilla")),
        Paso(id=2, nombre="Saltear B", puede_hacerse_en_paralelo=True, requiere=Requiere(fuente_calor="hornilla")),
    ]
    mem.secuenciar_por_capacidad(e)
    assert all(not p.puede_hacerse_en_paralelo for p in e.plan_actual.pasos)


def test_F7_rescate_actualiza_logs():
    e = nuevo_estado()
    e.fase_actual = "cocina_activa"
    e.plan_actual.pasos = [Paso(id=1, nombre="Sofreir ajo", riesgos=["ajo quemado"])]
    e.estado_cocina.paso_actual_id = 1
    e.messages = [{"role": "user", "content": "se me quemo el ajo!"}]
    v0 = e.plan_actual.version
    out = nodes.rescate_culinario({"estado": e})
    assert out["estado"].plan_actual.version == v0 + 1  # se versiono el cambio
    assert out["estado"].change_log  # cambio registrado
    assert out["estado"].cooking_log  # incidente registrado durante la cocina


def test_consulta_general_responde():
    from chefgraph.graph import MANEJADORES

    assert "consulta_general" in MANEJADORES
    e = nuevo_estado()
    e.messages = [{"role": "user", "content": "dame 5 platos italianos faciles para un principiante"}]
    out = nodes.consulta_general({"estado": e})
    assert out["respuesta"]  # responde algo no vacio
    assert e.messages[-1]["role"] == "assistant"  # queda registrado en la memoria
