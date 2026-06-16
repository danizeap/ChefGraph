"""Capa LLM agnostica del proveedor (capacidad state-model / runtime).

Selecciona el backend desde la variable de entorno `LLM_PROVIDER`:
  - openai     -> modelos OpenAI reales (coincide con la Practica 4).
  - anthropic  -> modelos Claude reales.
  - mock       -> backend determinista sin clave y sin red.

Si se pide un proveedor real pero no hay clave, se repliega a `mock` con un aviso,
para que la demo NUNCA falle de forma fatal durante la evaluacion.

El cambio de modelo small_fast / strong_realtime se decide con `modo` ("pre_cocina"
o "cocina_activa"); en este prototipo ambos pueden apuntar al mismo modelo real, pero
el estado refleja el cambio conceptual.
"""

from __future__ import annotations

import os

PRE_COOKING_MODEL = os.getenv("PRE_COOKING_MODEL", "gpt-4o-mini")
ACTIVE_COOKING_MODEL = os.getenv("ACTIVE_COOKING_MODEL", "gpt-4o")


class ClienteLLM:
    """Fachada unica para hablar con el LLM, sea cual sea el proveedor."""

    def __init__(self) -> None:
        self.provider = self._resolver_provider()
        self._cache: dict[tuple[str, bool], object] = {}
        # Procedencia de la ultima llamada (idea de YesChef): "mock", "llm_<modelo>" o "fallback_<Excp>".
        self.ultimo_modo: str = "init"

    @staticmethod
    def _resolver_provider() -> str:
        p = os.getenv("LLM_PROVIDER", "openai").strip().lower()
        if p == "mock":
            return "mock"
        if p == "openai" and not os.getenv("OPENAI_API_KEY"):
            print("[ChefGraph] OPENAI_API_KEY no encontrada -> usando backend 'mock'.")
            return "mock"
        if p == "anthropic" and not os.getenv("ANTHROPIC_API_KEY"):
            print("[ChefGraph] ANTHROPIC_API_KEY no encontrada -> usando backend 'mock'.")
            return "mock"
        if p not in ("openai", "anthropic"):
            print(f"[ChefGraph] LLM_PROVIDER='{p}' desconocido -> usando 'mock'.")
            return "mock"
        return p

    def _modelo(self, modo: str) -> str:
        return ACTIVE_COOKING_MODEL if modo == "cocina_activa" else PRE_COOKING_MODEL

    def _cliente_real(self, modelo: str, json_mode: bool):
        clave = (modelo, json_mode)
        if clave in self._cache:
            return self._cache[clave]
        if self.provider == "openai":
            from langchain_openai import ChatOpenAI

            kwargs = {"model": modelo, "temperature": 0.4}
            if json_mode:
                kwargs["model_kwargs"] = {"response_format": {"type": "json_object"}}
            cliente = ChatOpenAI(**kwargs)
        else:  # anthropic
            from langchain_anthropic import ChatAnthropic

            cliente = ChatAnthropic(model=modelo, temperature=0.4, max_tokens=1500)
        self._cache[clave] = cliente
        return cliente

    def chat(
        self,
        system: str,
        user: str,
        *,
        modo: str = "pre_cocina",
        tag: str | None = None,
        json_mode: bool = False,
    ) -> str:
        """Devuelve la respuesta del LLM como texto. `tag` guia al backend mock."""
        if self.provider == "mock":
            self.ultimo_modo = "mock"
            return _mock_responder(tag, system, user)
        modelo = self._modelo(modo)
        cliente = self._cliente_real(modelo, json_mode)
        try:
            resp = cliente.invoke([("system", system), ("human", user)])
            self.ultimo_modo = f"llm_{modelo}"
            return resp.content if isinstance(resp.content, str) else str(resp.content)
        except Exception as e:  # robustez: nunca tumbar el grafo por un fallo de red/API
            self.ultimo_modo = f"fallback_{type(e).__name__}"
            print(f"[ChefGraph] fallo de LLM ({type(e).__name__}); respuesta de respaldo mock.")
            return _mock_responder(tag, system, user)


# --- Backend mock determinista ------------------------------------------------

_PLAN_MOCK = (
    '{"receta_nombre":"Plato (mock)","complejidad_global":"media",'
    '"estrategia_ejecucion":"secuencial","pasos":['
    '{"id":1,"nombre":"Mise en place","descripcion":"Preparar y cortar los ingredientes.",'
    '"criticidad":"baja","atencion":"baja","check_in_segundos":600,'
    '"puede_hacerse_en_paralelo":true,"riesgos":[],"indicadores_exito":["todo listo"]},'
    '{"id":2,"nombre":"Coccion principal","descripcion":"Cocinar a fuego medio-alto.",'
    '"criticidad":"alta","atencion":"alta","check_in_segundos":60,'
    '"requiere_confirmacion_usuario":true,"riesgos":["sobrecoccion"],'
    '"indicadores_exito":["dorado uniforme"]},'
    '{"id":3,"nombre":"Emplatar","descripcion":"Servir y decorar.",'
    '"criticidad":"baja","atencion":"baja","check_in_segundos":300,'
    '"riesgos":[],"indicadores_exito":["buena presentacion"]}],'
    '"ingredientes_esperados":[{"nombre":"ingrediente principal","cantidad":"200","unidad":"g","esencial":true},'
    '{"nombre":"sal","cantidad":"al gusto","unidad":"","esencial":false}]}'
)


def _mock_responder(tag: str | None, system: str, user: str) -> str:
    """Respuestas canonicas y deterministas por tipo de llamada.

    Suficiente para que el grafo y la demo se ejecuten de principio a fin sin clave;
    el flujo es generico (no guionizado por escenario), pero nunca se rompe.
    """
    if tag == "extractor":
        return "{}"  # no cambiar ningun campo confirmado
    if tag == "viabilidad":
        return (
            '{"estado":"viable","motivos":["mock"],"riesgos":[],'
            '"decision":"proceder","propuesta":null}'
        )
    if tag == "plan":
        return _PLAN_MOCK
    if tag == "router_pre":
        return '{"next_node":"confirmacion_final","reason":"mock","updates":{}}'
    if tag == "router_activa":
        return '{"next_node":"siguiente_paso","reason":"mock","urgency":"baja","updates":{}}'
    if tag == "snapshot":
        return '{"resumen":"Snapshot mock listo para cocinar."}'
    if tag == "listo":
        return '{"listo": true, "motivo": "mock"}'
    if tag == "qa":
        return "Con gusto, aqui va una respuesta de cocina. (consulta mock; configura OPENAI_API_KEY para el LLM real)."
    # conversacion / por defecto
    return "De acuerdo, sigamos. (respuesta mock; configura OPENAI_API_KEY para el LLM real)."


# Instancia compartida perezosa.
_cliente_singleton: ClienteLLM | None = None


def obtener_cliente() -> ClienteLLM:
    global _cliente_singleton
    if _cliente_singleton is None:
        _cliente_singleton = ClienteLLM()
    return _cliente_singleton


def reiniciar_cliente() -> None:
    """Olvida el cliente cacheado para que el proximo `obtener_cliente()` relea el entorno.

    Lo usa la UI web (Streamlit) cuando el usuario introduce o cambia su clave/proveedor en caliente:
    al limpiar el singleton, el siguiente turno vuelve a resolver `LLM_PROVIDER` / `OPENAI_API_KEY`.
    """
    global _cliente_singleton
    _cliente_singleton = None
