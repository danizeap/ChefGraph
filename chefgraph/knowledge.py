"""Base de conocimiento local como fuente RAG (capacidad knowledge-base-rag).

Carga `data/*.json` y los consulta por palabra clave / coincidencia difusa (no por
clave exacta), recuperando hechos que luego se inyectan en los prompts de viabilidad,
mercado, planificacion y cocina activa. Esto satisface el requisito T1 (fuente externa
tipo base de datos / mock) entendido como retrieval-augmented generation.
"""

from __future__ import annotations

import functools
import json
import unicodedata
from pathlib import Path
from typing import Any, Optional

_DATA = Path(__file__).resolve().parent.parent / "data"


def _norm(s: str) -> str:
    """Minusculas sin acentos, para comparar de forma tolerante."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower().strip()


@functools.lru_cache(maxsize=None)
def _cargar(nombre: str) -> list[dict[str, Any]]:
    ruta = _DATA / nombre
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return []


def _coincide(consulta: str, candidato: dict[str, Any], campos: list[str]) -> bool:
    q = _norm(consulta)
    if not q:
        return False
    for campo in campos:
        valor = candidato.get(campo)
        textos = valor if isinstance(valor, list) else [valor]
        for t in textos:
            if not isinstance(t, str):
                continue
            n = _norm(t)
            if q in n or n in q or _solapan_palabras(q, n):
                return True
    return False


def _solapan_palabras(a: str, b: str) -> bool:
    pa, pb = set(a.split()), set(b.split())
    return bool(pa & pb)


def buscar_tecnica(nombre: str) -> Optional[dict[str, Any]]:
    for t in _cargar("techniques.json"):
        if _coincide(nombre, t, ["tecnica", "alias"]):
            return t
    return None


def buscar_sustitutos(ingrediente: str) -> Optional[dict[str, Any]]:
    for s in _cargar("substitutions.json"):
        if _coincide(ingrediente, s, ["ingrediente", "alias"]):
            return s
    return None


def reglas_equipo(plato: str) -> Optional[dict[str, Any]]:
    for r in _cargar("equipment_rules.json"):
        if _coincide(plato, r, ["plato_tipo", "alias"]):
            return r
    return None


def recuperar_contexto(
    *,
    plato: Optional[str] = None,
    ingredientes_faltantes: Optional[list[str]] = None,
    tecnica: Optional[str] = None,
) -> str:
    """Construye un bloque de hechos recuperados para inyectar en un prompt.

    Devuelve texto vacio si no hay coincidencias (el LLM sigue funcionando sin ellas).
    """
    lineas: list[str] = []

    if plato:
        regla = reglas_equipo(plato)
        if regla:
            lineas.append(
                f"- Equipo para '{plato}': requiere {regla.get('requerimientos')}; "
                f"riesgo de escala: {regla.get('riesgo_escala')}; "
                f"alternativas: {regla.get('alternativas')}."
            )

    for ing in ingredientes_faltantes or []:
        sus = buscar_sustitutos(ing)
        if sus:
            if sus.get("sustituible") is False:
                lineas.append(
                    f"- '{ing}' es esencial y no sustituible: {sus.get('impacto_si_falta')}"
                )
            else:
                lineas.append(
                    f"- Sustitutos de '{ing}' (rol: {sus.get('rol')}): {sus.get('sustitutos')}. "
                    f"Impacto si falta: {sus.get('impacto_si_falta', 'n/d')}."
                )

    if tecnica:
        t = buscar_tecnica(tecnica)
        if t:
            lineas.append(
                f"- Tecnica '{t.get('tecnica')}': criticidad {t.get('criticidad')}, "
                f"check-in {t.get('check_in_segundos')}s, riesgos {t.get('riesgos')}."
            )

    if not lineas:
        return ""
    return "Hechos recuperados de la base de conocimiento:\n" + "\n".join(lineas)
