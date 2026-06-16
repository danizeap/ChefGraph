"""Memoria persistida ENTRE sesiones (idea adoptada de YesChef): un JSON local que recuerda al usuario.

Guarda perfil (nivel, rol), restricciones de cocina (equipamiento), sustituciones que funcionaron e
incidentes de cocina. Al arrancar rehidrata el estado como DEFAULTS (la sesion SIEMPRE gana: solo
rellena lo vacio); al cerrar destila la sesion a memoria duradera con upsert idempotente por identidad.
Tolerante: un JSON corrupto o de otra version nunca rompe el arranque.

Privacidad: solo preferencias de cocina, NUNCA secretos. El fichero es local y va a .gitignore
(`data/*.local.json`). El Owner decide la ruta (CLI `--memory-path`, o por defecto en la UI visual).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .state import ChefState
from .utils import ahora_iso

VERSION = 1


def esquema_vacio() -> dict[str, Any]:
    return {
        "version": VERSION,
        "actualizado": None,
        "perfil": {},  # {nivel_cocina, rol_agente, detalle_explicacion}
        "cocina": {"fuentes_calor": [], "electrodomesticos": [], "utensilios": [], "limitaciones": []},
        "sustituciones_ok": [],  # [{de, a, plato}]
        "incidentes": [],  # [{evento, detalle, paso_id, resultado}]
        "preferencias": {},
    }


def _lista_str(v: Any) -> list[str]:
    return [str(x) for x in v if isinstance(x, str) and x.strip()] if isinstance(v, list) else []


def _lista_dict(v: Any) -> list[dict]:
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def _normalizar(data: Any) -> dict[str, Any]:
    """Carga defensiva: parte del esquema vacio y copia solo lo conocido y bien tipado."""
    out = esquema_vacio()
    if not isinstance(data, dict):
        return out
    out["actualizado"] = data.get("actualizado")
    if isinstance(data.get("perfil"), dict):
        out["perfil"].update({k: v for k, v in data["perfil"].items() if isinstance(v, str)})
    coc = data.get("cocina") if isinstance(data.get("cocina"), dict) else {}
    for k in out["cocina"]:
        out["cocina"][k] = _lista_str(coc.get(k))
    out["sustituciones_ok"] = _lista_dict(data.get("sustituciones_ok"))
    out["incidentes"] = _lista_dict(data.get("incidentes"))
    if isinstance(data.get("preferencias"), dict):
        out["preferencias"].update(data["preferencias"])
    return out


def cargar(path: str | Path) -> dict[str, Any]:
    """Lee el JSON de memoria (o devuelve el esquema vacio si no existe / esta corrupto)."""
    p = Path(path)
    if not p.exists():
        return esquema_vacio()
    try:
        return _normalizar(json.loads(p.read_text(encoding="utf-8")))
    except Exception:
        return esquema_vacio()


def guardar(path: str | Path, mem: dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(_normalizar(mem), indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")


def _extend_unico(dst: list, src: list) -> None:
    for x in src:
        if x not in dst:
            dst.append(x)


def _upsert(lista: list[dict], item: dict, claves: list[str]) -> None:
    ident = tuple(item.get(k) for k in claves)
    if any(tuple(x.get(k) for k in claves) == ident for x in lista):
        return
    lista.append(item)


def aplicar(estado: ChefState, mem: dict[str, Any]) -> ChefState:
    """Rehidrata el estado con la memoria como DEFAULTS: solo rellena lo que la sesion aun no dijo."""
    perfil = mem.get("perfil", {})
    if not estado.usuario.nivel_cocina and perfil.get("nivel_cocina"):
        estado.usuario.nivel_cocina = perfil["nivel_cocina"]
    if not estado.usuario.rol_agente and perfil.get("rol_agente"):
        estado.usuario.rol_agente = perfil["rol_agente"]
    if not estado.usuario.detalle_explicacion and perfil.get("detalle_explicacion"):
        estado.usuario.detalle_explicacion = perfil["detalle_explicacion"]
    coc = mem.get("cocina", {})
    _extend_unico(estado.cocina_disponible.fuentes_calor, coc.get("fuentes_calor", []))
    _extend_unico(estado.cocina_disponible.electrodomesticos, coc.get("electrodomesticos", []))
    _extend_unico(estado.cocina_disponible.utensilios, coc.get("utensilios", []))
    _extend_unico(estado.cocina_disponible.limitaciones, coc.get("limitaciones", []))
    estado.persisted_memory = _normalizar(mem)  # copia para inspeccion/UI
    return estado


def extraer(estado: ChefState, mem: dict[str, Any]) -> dict[str, Any]:
    """Destila el estado de fin de sesion a memoria duradera (upsert idempotente por identidad)."""
    out = _normalizar(mem)
    u = estado.usuario
    if u.nivel_cocina:
        out["perfil"]["nivel_cocina"] = u.nivel_cocina
    if u.rol_agente:
        out["perfil"]["rol_agente"] = u.rol_agente
    if u.detalle_explicacion:
        out["perfil"]["detalle_explicacion"] = u.detalle_explicacion
    c = estado.cocina_disponible
    _extend_unico(out["cocina"]["fuentes_calor"], c.fuentes_calor)
    _extend_unico(out["cocina"]["electrodomesticos"], c.electrodomesticos)
    _extend_unico(out["cocina"]["utensilios"], c.utensilios)
    _extend_unico(out["cocina"]["limitaciones"], c.limitaciones)
    plato = estado.plan_actual.receta_nombre or estado.servicio.plato_deseado
    for s in estado.mercado.sustituciones:
        if s.get("de") and s.get("a"):
            _upsert(out["sustituciones_ok"], {"de": s["de"], "a": s["a"], "plato": plato}, ["de", "a", "plato"])
    for ev in estado.cooking_log:
        es_rescate = ev.get("evento") == "rescate_culinario" or "rescate" in str(ev.get("detalle", "")).lower()
        if es_rescate:
            _upsert(
                out["incidentes"],
                {"evento": ev.get("evento"), "detalle": ev.get("detalle"),
                 "paso_id": ev.get("paso_id"), "resultado": ev.get("resultado")},
                ["evento", "detalle", "paso_id"],
            )
    out["actualizado"] = ahora_iso()
    return out


def aplicado_algo(mem: dict[str, Any]) -> bool:
    """¿Hay algo recordado que merezca avisar al usuario ('te recuerdo')?"""
    return bool(mem.get("perfil") or any(mem.get("cocina", {}).values())
                or mem.get("sustituciones_ok") or mem.get("incidentes"))
