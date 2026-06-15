"""Estado vivo de ChefGraph (capacidad `state-model`).

El estado completo de una sesion es un unico objeto JSON vivo, mutable y versionado
(doc maestro §5) mas el modelo de paso de coccion (§6). Aqui se definen la forma, los
nombres de campo y los valores por defecto seguros. Las reglas de mutacion (invariante
de versionado, logs) viven en `memory.py`, que es el unico que debe modificar el plan.

Se usa Pydantic v2 por dos motivos: validar las salidas JSON del LLM y poder volcar el
estado a JSON legible para que la demo muestre el "JSON vivo", el `change_log` y el
`cooking_log`.
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

# Vocabularios cerrados que el resto del sistema asume.
Fase = Literal["pre_cocina", "mercado", "cierre_pre_cocina", "cocina_activa"]
EstadoViabilidad = Literal["viable", "adaptable", "no_viable"]
DecisionViabilidad = Literal["proceder", "adaptar", "cambiar_plato", "recolectar_datos"]
Criticidad = Literal["alta", "media", "baja"]
EstadoPaso = Literal["pendiente", "en_curso", "completado"]

MODELO_PRE_COCINA = "small_fast"
MODELO_COCINA_ACTIVA = "strong_realtime"


class Runtime(BaseModel):
    modelo_actual: str = MODELO_PRE_COCINA
    modo_operacion: str = "pre_cocina"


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


class CocinaDisponible(BaseModel):
    fuentes_calor: list[str] = Field(default_factory=list)
    electrodomesticos: list[str] = Field(default_factory=list)
    utensilios: list[str] = Field(default_factory=list)
    capacidades: list[str] = Field(default_factory=list)
    limitaciones: list[str] = Field(default_factory=list)


class Ingredientes(BaseModel):
    en_casa: list[str] = Field(default_factory=list)
    faltantes: list[str] = Field(default_factory=list)
    confirmados_finales: list[str] = Field(default_factory=list)


class Mercado(BaseModel):
    necesita_ir: bool = False
    estado: str = "no_iniciado"
    lista_compra: list[dict[str, Any]] = Field(default_factory=list)
    comprado: list[str] = Field(default_factory=list)
    no_encontrado: list[str] = Field(default_factory=list)
    sustituciones: list[dict[str, Any]] = Field(default_factory=list)
    presupuesto_afectado: bool = False


class Viabilidad(BaseModel):
    estado: Optional[EstadoViabilidad] = None
    motivos: list[str] = Field(default_factory=list)
    riesgos: list[str] = Field(default_factory=list)
    decision: Optional[DecisionViabilidad] = None
    propuesta: Optional[str] = None


class Requiere(BaseModel):
    fuente_calor: Optional[str] = None
    utensilios: list[str] = Field(default_factory=list)


class Paso(BaseModel):
    """Modelo de paso de coccion (doc maestro §6).

    Lleva metadatos suficientes para gestionar silencios, criticidad, paralelizacion,
    puntos de no retorno y confirmaciones obligatorias desde el propio paso.
    """

    id: int
    nombre: str
    descripcion: str = ""
    estado: EstadoPaso = "pendiente"
    complejidad: Optional[Criticidad] = None
    tiempo_estimado_min: Optional[int] = None
    atencion: Optional[Criticidad] = None
    criticidad: Optional[Criticidad] = None
    check_in_segundos: Optional[int] = None
    requiere_intervencion_activa: bool = False
    requiere_confirmacion_usuario: bool = False
    punto_no_retorno: bool = False
    requiere: Requiere = Field(default_factory=Requiere)
    puede_hacerse_en_paralelo: bool = False
    riesgos: list[str] = Field(default_factory=list)
    indicadores_exito: list[str] = Field(default_factory=list)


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
    criticidad_paso: Optional[Criticidad] = None
    silencio_permitido_segundos: Optional[int] = None
    ultima_interaccion: Optional[str] = None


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
    datos_pendientes: list[str] = Field(default_factory=list)
    change_log: list[dict[str, Any]] = Field(default_factory=list)
    cooking_log: list[dict[str, Any]] = Field(default_factory=list)
    messages: list[dict[str, str]] = Field(default_factory=list)

    def a_json(self, *, indent: int = 2) -> str:
        """Vuelca el estado vivo a JSON legible (para mostrar en la demo)."""
        return self.model_dump_json(indent=indent)


def nuevo_estado() -> ChefState:
    """Crea el esqueleto de estado de una sesion nueva con valores por defecto seguros."""
    return ChefState()


def cargar_estado(data: dict[str, Any]) -> ChefState:
    """Valida y construye un ChefState a partir de un dict (p. ej. salida del LLM)."""
    return ChefState.model_validate(data)


def fase_valida(fase: str) -> bool:
    return fase in ("pre_cocina", "mercado", "cierre_pre_cocina", "cocina_activa")
