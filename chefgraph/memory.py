"""Invariante de versionado, logs y merge de estado (capacidad state-model, SoT).

Este modulo es la UNICA fuente de verdad para:
  - el invariante de versionado del plan (doc maestro §2),
  - la forma de las entradas de `change_log` y `cooking_log` (§11),
  - la derivacion de la ventana de silencio,
  - el merge de `updates` (parciales/anidados/con clave punteada) en el estado vivo.

El resto de capacidades llama aqui en vez de reimplementar estas reglas.
"""

from __future__ import annotations

from typing import Any

from .state import ChefState, Paso, cargar_estado
from .utils import ahora_iso

# Cambios que invalidan el plan aprobado y obligan a reevaluar antes del delantal.
DISPARADORES_INVALIDACION = {
    "servicio.plato_deseado",
    "servicio.personas",
    "cocina_disponible",
    "ingredientes.confirmados_finales",
    "viabilidad.estado",
    "plan_actual.pasos",
}


def _set_dotted(d: dict[str, Any], clave: str, valor: Any) -> None:
    partes = clave.split(".")
    cur = d
    for p in partes[:-1]:
        cur = cur.setdefault(p, {})
        if not isinstance(cur, dict):
            return
    cur[partes[-1]] = valor


def _deep_merge(base: dict[str, Any], upd: dict[str, Any]) -> dict[str, Any]:
    for k, v in upd.items():
        if "." in k:  # soporta claves punteadas tipo "estado_cocina.criticidad_paso"
            _set_dotted(base, k, v)
        elif isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_merge(base[k], v)
        else:
            base[k] = v
    return base


def aplicar_updates(estado: ChefState, updates: dict[str, Any]) -> ChefState:
    """Mezcla un dict de updates (del extractor o de un router) en el estado vivo.

    Es tolerante: si el resultado no valida, conserva el estado anterior.
    """
    if not updates:
        return estado
    # Intento completo.
    base = estado.model_dump()
    _deep_merge(base, updates)
    try:
        return cargar_estado(base)
    except Exception:
        pass
    # Fallback granular: aplica clave por clave; descarta SOLO las que no validan.
    out = estado
    for k, v in updates.items():
        b = out.model_dump()
        _deep_merge(b, {k: v})
        try:
            out = cargar_estado(b)
        except Exception as e:
            print(f"[ChefGraph] update '{k}' ignorado: {type(e).__name__}")
    return out


def registrar_cambio(
    estado: ChefState,
    *,
    fase: str,
    cambio: str,
    motivo: str,
    impacto: str = "",
    durante_cocina: bool = False,
    invalida: bool = False,
    bloqueantes: list[str] | None = None,
) -> ChefState:
    """Aplica el invariante de versionado de forma atomica."""
    estado.plan_actual.version += 1
    estado.change_log.append(
        {
            "version": estado.plan_actual.version,
            "fase": fase,
            "cambio": cambio,
            "motivo": motivo,
            "impacto": impacto,
        }
    )
    if durante_cocina:
        estado.cooking_log.append(
            {
                "turno": len(estado.cooking_log) + 1,
                "evento": "cambio_plan",
                "detalle": cambio,
                "paso_id": estado.estado_cocina.paso_actual_id,
                "resultado": impacto or "plan actualizado",
            }
        )
    if invalida:
        estado.handoff.ready_to_cook = False
        for b in bloqueantes or ["viabilidad_no_reevaluada"]:
            if b not in estado.handoff.bloqueantes:
                estado.handoff.bloqueantes.append(b)
    return estado


def registrar_evento_cocina(
    estado: ChefState,
    *,
    evento: str,
    detalle: str,
    paso_id: int | None = None,
    resultado: str = "",
) -> ChefState:
    estado.cooking_log.append(
        {
            "turno": len(estado.cooking_log) + 1,
            "evento": evento,
            "detalle": detalle,
            "paso_id": paso_id if paso_id is not None else estado.estado_cocina.paso_actual_id,
            "resultado": resultado,
        }
    )
    estado.estado_cocina.ultima_interaccion = ahora_iso()
    return estado


def derivar_silencio(estado: ChefState, paso: Paso | None) -> ChefState:
    """silencio_permitido_segundos = check_in_segundos del paso activo, con respaldo seguro."""
    DEFECTO_CRITICO = 45
    if paso is None:
        estado.estado_cocina.silencio_permitido_segundos = DEFECTO_CRITICO
        return estado
    estado.estado_cocina.criticidad_paso = paso.criticidad
    if paso.check_in_segundos is not None:
        estado.estado_cocina.silencio_permitido_segundos = paso.check_in_segundos
    else:
        estado.estado_cocina.silencio_permitido_segundos = DEFECTO_CRITICO
    return estado


def secuenciar_por_capacidad(estado: ChefState) -> ChefState:
    """F5: secuencia los pasos paralelos cuando la cocina no soporta paralelismo.

    Regla: si hay <= 1 fuente de calor y mas de un paso marcado paralelo requiere fuente
    de calor, esos pasos no pueden ejecutarse a la vez; se marcan como no paralelos y se
    registra el motivo en la estrategia de ejecucion.
    """
    n_calor = len(estado.cocina_disponible.fuentes_calor)
    paralelos = [
        p
        for p in estado.plan_actual.pasos
        if p.puede_hacerse_en_paralelo and p.requiere and p.requiere.fuente_calor
    ]
    if n_calor <= 1 and len(paralelos) > 1:
        for p in paralelos:
            p.puede_hacerse_en_paralelo = False
        nota = "secuencial por capacidad de calor limitada"
        actual = estado.plan_actual.estrategia_ejecucion or ""
        if nota not in actual:
            estado.plan_actual.estrategia_ejecucion = (f"{actual} ({nota})").strip()
    return estado


def anadir_mensaje(estado: ChefState, role: str, content: str) -> ChefState:
    estado.messages.append({"role": role, "content": content})
    return estado
