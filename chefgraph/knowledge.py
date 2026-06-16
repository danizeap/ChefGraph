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


# --- Recuperacion ESTRUCTURADA con scoring y fuentes (idea de YesChef) ---------

def _puntuar(terminos: set[str], candidato: dict[str, Any], pesos: dict[str, int]) -> int:
    """Suma de pesos por campo cuyo texto coincide con algun termino de la consulta."""
    total = 0
    for campo, peso in pesos.items():
        valor = candidato.get(campo)
        textos = valor if isinstance(valor, list) else [valor]
        for t in textos:
            if not isinstance(t, str):
                continue
            n = _norm(t)
            palabras = set(n.split())
            if any(q in n or q in palabras for q in terminos):
                total += peso
                break  # cada campo cuenta una vez
    return total


def recuperar_estructurado(
    *,
    plato: Optional[str] = None,
    mensaje: Optional[str] = None,
    tecnica: Optional[str] = None,
    nivel: Optional[str] = None,
    criticidad: Optional[str] = None,
    ingredientes_faltantes: Optional[list[str]] = None,
    top_k: int = 3,
) -> dict[str, Any]:
    """RAG estructurado por turno: puntua data/*.json por varios campos (pesos), devuelve el top-K por
    categoria y las FUENTES que aportaron, para trazabilidad. Determinista, sin LLM. Se materializa en
    `state.retrieval_context` una vez por turno (idea de la version YesChef de Pablo)."""
    terminos: set[str] = set()
    for s in (plato, mensaje, tecnica):
        if s:
            terminos |= {w for w in _norm(s).split() if len(w) > 2}
    for ing in ingredientes_faltantes or []:
        terminos |= {w for w in _norm(ing).split() if len(w) > 2}

    def _rank(archivo: str, pesos: dict[str, int], proyec: list[str]) -> list[dict[str, Any]]:
        if not terminos:
            return []
        puntuados = []
        for c in _cargar(archivo):
            sc = _puntuar(terminos, c, pesos)
            if sc > 0:
                item = {k: c.get(k) for k in proyec if k in c}
                item["_score"] = sc
                puntuados.append(item)
        puntuados.sort(key=lambda x: (-x["_score"], str(next((x.get(p) for p in proyec if x.get(p)), ""))))
        return puntuados[:top_k]

    tecnicas = _rank("techniques.json", {"tecnica": 4, "alias": 4, "riesgos": 2, "indicadores_exito": 1},
                     ["tecnica", "criticidad", "check_in_segundos", "riesgos"])
    sustituciones = _rank("substitutions.json", {"ingrediente": 4, "alias": 4, "rol": 2},
                          ["ingrediente", "rol", "sustitutos", "sustituible"])
    equipo = _rank("equipment_rules.json", {"plato_tipo": 4, "alias": 4, "requerimientos": 2},
                   ["plato_tipo", "requerimientos", "riesgo_escala", "alternativas"])

    sources = [a for a, items in (("techniques.json", tecnicas), ("substitutions.json", sustituciones),
                                  ("equipment_rules.json", equipo)) if items]
    filtros = {k: v for k, v in {"plato": plato, "tecnica_o_mensaje": tecnica or mensaje,
                                 "nivel": nivel, "criticidad": criticidad}.items() if v}
    return {"filtros": filtros, "tecnicas": tecnicas, "sustituciones": sustituciones,
            "equipo": equipo, "sources": sources}
