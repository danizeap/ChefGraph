"""Estado vivo de ChefGraph (capacidad `state-model`).

El estado completo de una sesion es un unico objeto JSON vivo, mutable y versionado
(doc maestro §5) mas el modelo de paso de coccion (§6). Aqui se definen la forma, los
nombres de campo y los valores por defecto seguros. Las reglas de mutacion (invariante
de versionado, logs) viven en `memory.py`.

Se usa Pydantic v2 con **validadores tolerantes** (`mode="before"`) en todos los campos que
rellena el LLM: el modelo real devuelve valores variados ("muy baja", `false`, "3 min", "no
viable"...) y los normalizamos en lugar de romper. La robustez es un criterio de evaluacion.
"""

from __future__ import annotations

import re
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

# Vocabularios de referencia (los campos que rellena el LLM se normalizan a estos).
Fase = Literal["pre_cocina", "mercado", "cierre_pre_cocina", "cocina_activa"]
EstadoPaso = Literal["pendiente", "en_curso", "completado"]

MODELO_PRE_COCINA = "small_fast"
MODELO_COCINA_ACTIVA = "strong_realtime"

# Evento sintetico de silencio/timeout que inyectan los drivers wall-clock (CLI, reloj, web).
EVENTO_SILENCIO = "__silencio__"


# --- Normalizadores tolerantes ------------------------------------------------

def _a_int(v: Any) -> Optional[int]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(v)
    m = re.search(r"-?\d+", str(v))
    return int(m.group()) if m else None


def _a_float(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(v))
    return float(m.group().replace(",", ".")) if m else None


def _a_nivel(v: Any) -> Optional[str]:
    if v is None:
        return None
    s = str(v).strip().lower()
    if "alt" in s:
        return "alta"
    if "baj" in s:
        return "baja"
    if "medi" in s or "moder" in s:
        return "media"
    return None


def _a_estado_viab(v: Any) -> Optional[str]:
    if v is None:
        return None
    s = str(v).strip().lower().replace(" ", "_")
    if "no_viable" in s or "inviable" in s or s == "no":
        return "no_viable"
    if "adapt" in s:
        return "adaptable"
    if "viable" in s:
        return "viable"
    return None


def _a_lista_str(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [v] if v.strip() else []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v if x is not None and str(x).strip()]
    return []


# --- Modelos ------------------------------------------------------------------

class Runtime(BaseModel):
    modelo_actual: str = MODELO_PRE_COCINA
    modo_operacion: str = "pre_cocina"
    # Procedencia de la ultima decision de ruta (trazabilidad; inspirado en el `router_mode` de YesChef):
    # "override_*" (regla determinista), "llm_<modelo>", "fallback_<Excp>", "anti_retroceso", "deterministico_silencio".
    ruta_nodo: Optional[str] = None
    ruta_modo: Optional[str] = None
    ruta_razon: Optional[str] = None


class EstadoUsuario(BaseModel):
    estres: Optional[str] = None
    manos_ocupadas: bool = False
    prefiere_respuestas_cortas: bool = False


class Usuario(BaseModel):
    nivel_cocina: Optional[str] = None
    rol_agente: Optional[str] = None
    detalle_explicacion: Optional[str] = None
    estado_actual: EstadoUsuario = Field(default_factory=EstadoUsuario)


class Servicio(BaseModel):
    plato_deseado: Optional[str] = None
    personas: Optional[int] = None
    ocasion: Optional[str] = None
    tiempo_disponible_min: Optional[int] = None
    presupuesto: Optional[float] = None
    restricciones: list[str] = Field(default_factory=list)
    preferencias: list[str] = Field(default_factory=list)

    @field_validator("personas", "tiempo_disponible_min", mode="before")
    @classmethod
    def _vi(cls, v):
        return _a_int(v)

    @field_validator("presupuesto", mode="before")
    @classmethod
    def _vf(cls, v):
        return _a_float(v)

    @field_validator("restricciones", "preferencias", mode="before")
    @classmethod
    def _vl(cls, v):
        return _a_lista_str(v)


class CocinaDisponible(BaseModel):
    fuentes_calor: list[str] = Field(default_factory=list)
    electrodomesticos: list[str] = Field(default_factory=list)
    utensilios: list[str] = Field(default_factory=list)
    capacidades: list[str] = Field(default_factory=list)
    limitaciones: list[str] = Field(default_factory=list)

    @field_validator("*", mode="before")
    @classmethod
    def _vl(cls, v):
        return _a_lista_str(v)


class Ingredientes(BaseModel):
    en_casa: list[str] = Field(default_factory=list)
    faltantes: list[str] = Field(default_factory=list)
    confirmados_finales: list[str] = Field(default_factory=list)
    # Ingredientes que la receta necesita idealmente, con cantidad/rol (informativo, idea de YesChef).
    # NO bloquea el flujo: lo que de verdad falta es `faltantes`. Cada item: {nombre, cantidad, unidad, esencial}.
    esperados: list[dict[str, Any]] = Field(default_factory=list)

    @field_validator("en_casa", "faltantes", "confirmados_finales", mode="before")
    @classmethod
    def _vl(cls, v):
        return _a_lista_str(v)

    @field_validator("esperados", mode="before")
    @classmethod
    def _ve(cls, v):
        if v is None:
            return []
        if isinstance(v, dict):
            v = [v]
        if isinstance(v, (list, tuple)):
            return [x if isinstance(x, dict) else {"nombre": str(x)}
                    for x in v if x is not None and (isinstance(x, dict) or str(x).strip())]
        return []


class Mercado(BaseModel):
    necesita_ir: bool = False
    estado: str = "no_iniciado"
    lista_compra: list[dict[str, Any]] = Field(default_factory=list)
    comprado: list[str] = Field(default_factory=list)
    no_encontrado: list[str] = Field(default_factory=list)
    sustituciones: list[dict[str, Any]] = Field(default_factory=list)
    presupuesto_afectado: bool = False

    @field_validator("comprado", "no_encontrado", mode="before")
    @classmethod
    def _vl(cls, v):
        return _a_lista_str(v)

    @field_validator("lista_compra", "sustituciones", mode="before")
    @classmethod
    def _vd(cls, v):
        if v is None:
            return []
        if isinstance(v, dict):
            v = [v]
        if isinstance(v, (list, tuple)):
            return [x if isinstance(x, dict) else {"item": str(x)} for x in v if x is not None]
        return []


class Viabilidad(BaseModel):
    estado: Optional[str] = None  # normalizado a viable/adaptable/no_viable
    motivos: list[str] = Field(default_factory=list)
    riesgos: list[str] = Field(default_factory=list)
    decision: Optional[str] = None
    propuesta: Optional[str] = None

    @field_validator("estado", mode="before")
    @classmethod
    def _ve(cls, v):
        return _a_estado_viab(v)

    @field_validator("motivos", "riesgos", mode="before")
    @classmethod
    def _vl(cls, v):
        return _a_lista_str(v)


class Requiere(BaseModel):
    fuente_calor: Optional[str] = None
    utensilios: list[str] = Field(default_factory=list)

    @field_validator("fuente_calor", mode="before")
    @classmethod
    def _vfc(cls, v):
        return v if isinstance(v, str) and v.strip() else None

    @field_validator("utensilios", mode="before")
    @classmethod
    def _vu(cls, v):
        return _a_lista_str(v)


class Paso(BaseModel):
    """Modelo de paso de coccion (doc maestro §6), con normalizacion tolerante."""

    id: int
    nombre: str
    descripcion: str = ""
    estado: EstadoPaso = "pendiente"
    complejidad: Optional[str] = None
    tiempo_estimado_min: Optional[int] = None
    atencion: Optional[str] = None
    criticidad: Optional[str] = None
    check_in_segundos: Optional[int] = None
    requiere_intervencion_activa: bool = False
    requiere_confirmacion_usuario: bool = False
    punto_no_retorno: bool = False
    requiere: Requiere = Field(default_factory=Requiere)
    puede_hacerse_en_paralelo: bool = False
    riesgos: list[str] = Field(default_factory=list)
    indicadores_exito: list[str] = Field(default_factory=list)

    @field_validator("estado", mode="before")
    @classmethod
    def _vep(cls, v):
        if v is None:
            return "pendiente"
        s = str(v).strip().lower()
        if "complet" in s or "hecho" in s or "done" in s:
            return "completado"
        if "curso" in s or "progr" in s:
            return "en_curso"
        return "pendiente"

    @field_validator("complejidad", "atencion", "criticidad", mode="before")
    @classmethod
    def _vn(cls, v):
        return _a_nivel(v)

    @field_validator("tiempo_estimado_min", "check_in_segundos", mode="before")
    @classmethod
    def _vi(cls, v):
        return _a_int(v)

    @field_validator("riesgos", "indicadores_exito", mode="before")
    @classmethod
    def _vl(cls, v):
        return _a_lista_str(v)


class PlanActual(BaseModel):
    version: int = 1
    receta_nombre: Optional[str] = None
    complejidad_global: Optional[str] = None
    estrategia_ejecucion: Optional[str] = None
    pasos: list[Paso] = Field(default_factory=list)


class EstadoCocina(BaseModel):
    paso_actual_id: Optional[int] = None
    pasos_completados: list[int] = Field(default_factory=list)
    pasos_pendientes: list[int] = Field(default_factory=list)
    criticidad_paso: Optional[str] = None
    silencio_permitido_segundos: Optional[int] = None
    ultima_interaccion: Optional[str] = None

    @field_validator("criticidad_paso", mode="before")
    @classmethod
    def _vc(cls, v):
        return _a_nivel(v)

    @field_validator("silencio_permitido_segundos", mode="before")
    @classmethod
    def _vi(cls, v):
        return _a_int(v)


class Handoff(BaseModel):
    ready_to_cook: bool = False
    bloqueantes: list[str] = Field(default_factory=list)
    condiciones_cumplidas: list[str] = Field(default_factory=list)
    snapshot_delantal: Optional[dict[str, Any]] = None


class ChefState(BaseModel):
    """El JSON vivo completo de una sesion de ChefGraph (doc maestro §5)."""

    fase_actual: Fase = "pre_cocina"
    runtime: Runtime = Field(default_factory=Runtime)
    usuario: Usuario = Field(default_factory=Usuario)
    servicio: Servicio = Field(default_factory=Servicio)
    cocina_disponible: CocinaDisponible = Field(default_factory=CocinaDisponible)
    ingredientes: Ingredientes = Field(default_factory=Ingredientes)
    mercado: Mercado = Field(default_factory=Mercado)
    viabilidad: Viabilidad = Field(default_factory=Viabilidad)
    plan_actual: PlanActual = Field(default_factory=PlanActual)
    estado_cocina: EstadoCocina = Field(default_factory=EstadoCocina)
    handoff: Handoff = Field(default_factory=Handoff)
    # Contexto RAG estructurado del turno (idea YesChef): {filtros, tecnicas, sustituciones, equipo, sources}.
    retrieval_context: dict[str, Any] = Field(default_factory=dict)
    # Copia (para inspeccion/UI) de la memoria persistida entre sesiones rehidratada al arrancar.
    persisted_memory: dict[str, Any] = Field(default_factory=dict)
    datos_pendientes: list[str] = Field(default_factory=list)
    change_log: list[dict[str, Any]] = Field(default_factory=list)
    cooking_log: list[dict[str, Any]] = Field(default_factory=list)
    messages: list[dict[str, str]] = Field(default_factory=list)

    @field_validator("datos_pendientes", mode="before")
    @classmethod
    def _vdp(cls, v):
        return _a_lista_str(v)

    def a_json(self, *, indent: int = 2) -> str:
        return self.model_dump_json(indent=indent)


def nuevo_estado() -> ChefState:
    """Esqueleto de estado de una sesion nueva con valores por defecto seguros."""
    return ChefState()


def cargar_estado(data: dict[str, Any]) -> ChefState:
    """Valida y construye un ChefState a partir de un dict (p. ej. salida del LLM)."""
    return ChefState.model_validate(data)


def fase_valida(fase: str) -> bool:
    return fase in ("pre_cocina", "mercado", "cierre_pre_cocina", "cocina_activa")
