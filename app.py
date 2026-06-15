"""Demo CLI de ChefGraph.

Uso:
    python app.py                      # conversacion interactiva
    python app.py --scenario caso1     # ejecuta un caso guionizado de extremo a extremo
    python app.py --scenario caso1 --json   # ademas vuelca el JSON vivo final
    python app.py --mock               # fuerza el backend sin clave

Para grabar la transcripcion de prueba:
    python app.py --scenario caso1 > examples/conversation_full_market.md
"""

from __future__ import annotations

import argparse
import os
import sys

# Forzar UTF-8 en stdout para que emojis/acentos funcionen en consola Windows
# y al redirigir a un archivo (la transcripcion de prueba).
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

from chefgraph.graph import ChefGraph
from chefgraph.llm import obtener_cliente

# Guiones de los casos de prueba obligatorios (doc maestro §14).
ESCENARIOS: dict[str, list[str]] = {
    "caso1": [
        "Quiero hacer pasta con tomate y chorizo para 2 personas. Soy principiante.",
        "Tengo pasta y tomate en casa. Tengo una hornilla y una sarten.",
        "Vale, dime que necesito comprar.",
        "No encontre chorizo en el supermercado.",
        "Perfecto, compre la panceta entonces. Creo que ya tengo todo.",
        "Delantal puesto, estoy listo, empecemos!",
        "Hecho el primer paso, que sigue?",
        "Listo, siguiente.",
        "Creo que ya esta el plato. Cerramos?",
    ],
    "caso2": [
        "Quiero hacer Beef Wellington para 4. Soy principiante.",
        "Solo tengo una sarten y una hornilla, no tengo horno.",
        "Vale, que me propones entonces?",
    ],
    "caso3": [
        "Quiero hacer risotto para 10 personas. Nivel intermedio.",
        "Solo tengo una olla pequena y una hornilla.",
        "Entiendo, como lo hacemos viable?",
    ],
    "caso4": [
        "Estoy haciendo una salsa de tomate con ajo para 2, nivel principiante, tengo todo en casa, una hornilla y una sarten.",
        "Vale, generame el plan paso a paso.",
        "Delantal puesto, listo, empecemos!",
        "Se me quemo el ajo! que hago?",
    ],
    "caso5": [
        "Quiero hacer un filete con cebolla pochada para 2, nivel intermedio, tengo todo, una hornilla y una sarten.",
        "Generame el plan, por favor.",
        "Listo, delantal puesto, empecemos!",
        "Estoy cortando la cebolla, voy lento.",
        "Vale, ahora estoy sellando la carne.",
    ],
    "qa": [
        "dame 5 platos italianos faciles para un principiante total",
        "de donde viene la carbonara y que lleva de verdad?",
        "que vino marida bien con una pasta carbonara?",
    ],
}

TITULOS = {
    "caso1": "Caso 1 — Flujo completo con mercado y sustitucion",
    "caso2": "Caso 2 — Plato no viable (Beef Wellington sin horno)",
    "caso3": "Caso 3 — Escala/equipamiento (risotto para 10)",
    "caso4": "Caso 4 — Error durante la cocina (ajo quemado)",
    "caso5": "Caso 5 — Silencio simple vs silencio critico",
    "qa": "Consulta libre — GPT para cocina (informacion y sugerencias)",
}


def ejecutar_escenario(nombre: str, volcar_json: bool) -> None:
    guion = ESCENARIOS[nombre]
    cg = ChefGraph()
    proveedor = obtener_cliente().provider
    print(f"# ChefGraph — {TITULOS.get(nombre, nombre)}\n")
    print(f"**Proveedor LLM:** `{proveedor}`  ·  **Escenario:** `{nombre}`\n")
    for msg in guion:
        print(f"> 👤 **Usuario:** {msg}\n")
        resp = cg.turno(msg)
        print(f"🍳 **ChefGraph** _(fase: {cg.estado.fase_actual})_: {resp}\n")

    print("\n## Estado final relevante\n")
    e = cg.estado
    print(f"- Receta: `{e.plan_actual.receta_nombre}` · plan v{e.plan_actual.version} · pasos: {len(e.plan_actual.pasos)}")
    print(f"- Viabilidad: `{e.viabilidad.estado}` · ready_to_cook: `{e.handoff.ready_to_cook}`")
    print(f"- Sustituciones: {e.mercado.sustituciones}")
    print(f"\n### change_log ({len(e.change_log)})\n")
    for c in e.change_log:
        print(f"- v{c.get('version')} [{c.get('fase')}] {c.get('cambio')} — {c.get('motivo')}")
    print(f"\n### cooking_log ({len(e.cooking_log)})\n")
    for c in e.cooking_log:
        print(f"- t{c.get('turno')} {c.get('evento')}: {c.get('detalle')} → {c.get('resultado')}")
    if volcar_json:
        print("\n## JSON vivo final\n\n```json")
        print(e.a_json())
        print("```")


def interactivo() -> None:
    cg = ChefGraph()
    proveedor = obtener_cliente().provider
    print(f"ChefGraph (proveedor: {proveedor}). Escribe tu mensaje, 'salir' para terminar, 'estado' para ver el JSON.\n")
    while True:
        try:
            msg = input("👤 > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if msg.lower() in ("salir", "exit", "quit"):
            break
        if msg.lower() == "estado":
            print(cg.estado.a_json())
            continue
        if not msg:
            continue
        print(f"🍳 ({cg.estado.fase_actual}): {cg.turno(msg)}\n")


def main() -> None:
    ap = argparse.ArgumentParser(description="Demo de ChefGraph.")
    ap.add_argument("--scenario", choices=list(ESCENARIOS), help="ejecuta un caso guionizado")
    ap.add_argument("--json", action="store_true", help="vuelca el JSON vivo final")
    ap.add_argument("--mock", action="store_true", help="fuerza el backend sin clave")
    args = ap.parse_args()
    if args.mock:
        os.environ["LLM_PROVIDER"] = "mock"
    if args.scenario:
        ejecutar_escenario(args.scenario, args.json)
    else:
        interactivo()


if __name__ == "__main__":
    main()
