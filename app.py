"""Demo CLI de ChefGraph.

Uso:
    python app.py                      # interactivo (Nivel 1: input con timeout = silencio wall-clock)
    python app.py --reloj              # interactivo (Nivel 2: reloj de fondo que hace check-ins solo)
    python app.py --scenario caso1     # ejecuta un caso guionizado de extremo a extremo
    python app.py --scenario caso1 --json   # ademas vuelca el JSON vivo final
    python app.py --mock               # fuerza el backend sin clave

Para el Nivel 3 (servidor web/voz en tiempo real) ver `server.py`.

Para grabar una transcripcion de prueba:
    python app.py --scenario caso1 > examples/conversation_full_market.md
"""

from __future__ import annotations

import argparse
import os
import queue
import sys
import threading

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

from chefgraph.clock import RelojSesion
from chefgraph.graph import ChefGraph
from chefgraph.llm import obtener_cliente
from chefgraph.prompts import WELCOME
from chefgraph.silence import SILENCIO_MAX_CHECKINS, ventana_efectiva
from chefgraph.state import EVENTO_SILENCIO

# Guiones de los casos de prueba obligatorios (doc maestro §14) + consulta libre.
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


# --- Nivel 1: lectura de stdin con timeout (el timeout = evento de silencio) ---

_SIN_ENTRADA = object()  # centinela: no llego input dentro del timeout


class _Lector:
    """Hilo lector persistente de stdin: permite leer con timeout sin perder lineas ni
    apilar lecturas (un unico lector vive toda la sesion)."""

    def __init__(self) -> None:
        self._cola: queue.Queue = queue.Queue()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        while True:
            try:
                self._cola.put(input())
            except EOFError:
                self._cola.put(None)
                break

    def leer(self, timeout):
        try:
            if timeout and timeout > 0:
                return self._cola.get(timeout=timeout)
            return self._cola.get()
        except queue.Empty:
            return _SIN_ENTRADA


def _cargar_memoria(cg: ChefGraph, memory_path: str | None) -> dict:
    """Carga la memoria persistida (si hay ruta) y la aplica como defaults al estado de la sesion."""
    if not memory_path:
        return {}
    from chefgraph import memory_store

    mem = memory_store.cargar(memory_path)
    cg.estado = memory_store.aplicar(cg.estado, mem)
    if memory_store.aplicado_algo(mem):
        print("🧠 Te recuerdo de antes (perfil y cocina precargados).\n")
    return mem


def _guardar_memoria(cg: ChefGraph, memory_path: str | None, mem: dict) -> None:
    if not memory_path:
        return
    from chefgraph import memory_store

    memory_store.guardar(memory_path, memory_store.extraer(cg.estado, mem))
    print("🧠 Memoria guardada para la próxima vez.")


def interactivo(memory_path: str | None = None) -> None:
    """Nivel 1: input con timeout. Si el usuario calla en un paso critico, el timeout
    salta y se inyecta un evento de silencio -> check-in."""
    cg = ChefGraph()
    mem = _cargar_memoria(cg, memory_path)
    print(f"[ChefGraph — Nivel 1 (input con timeout) · proveedor: {obtener_cliente().provider} · comandos: 'salir' 'estado' 'demo']\n")
    print(f"🍳 {WELCOME}\n")
    lector = _Lector()
    paso_vigilado = None
    disparos = 0
    while True:
        snap = cg.snapshot_silencio()
        ventana = None
        if snap["fase"] == "cocina_activa" and snap["critico"]:
            if snap["paso_id"] != paso_vigilado:
                paso_vigilado = snap["paso_id"]
                disparos = 0
            if disparos < SILENCIO_MAX_CHECKINS:
                ventana = ventana_efectiva(snap["ventana"], True)  # defecto seguro si falta
        print("👤 > ", end="", flush=True)
        msg = lector.leer(ventana)
        if msg is _SIN_ENTRADA:
            print()
            disparos += 1
            print(f"🍳 (check-in tras {ventana}s de silencio): {cg.turno(EVENTO_SILENCIO)}\n")
            continue
        if msg is None:
            _guardar_memoria(cg, memory_path, mem)
            break
        msg = msg.strip()
        disparos = 0  # actividad real del usuario: reinicia el freno
        if msg.lower() in ("salir", "exit", "quit"):
            _guardar_memoria(cg, memory_path, mem)
            break
        if msg.lower() in ("demo", "/demo"):
            paso_vigilado = None
            print(f"🍳 {cg.iniciar_demo_cocina()}\n")
            continue
        if msg.lower() == "estado":
            print(cg.estado.a_json())
            continue
        if not msg:
            continue
        print(f"🍳 ({cg.estado.fase_actual}): {cg.turno(msg)}\n")


def interactivo_reloj(memory_path: str | None = None) -> None:
    """Nivel 2: reloj de fondo. Un hilo vigila el silencio y hace check-ins por su cuenta
    mientras tu escribes normalmente."""
    cg = ChefGraph()
    mem = _cargar_memoria(cg, memory_path)
    print(f"[ChefGraph — Nivel 2 (reloj de fondo) · proveedor: {obtener_cliente().provider} · comandos: 'salir' 'estado' 'demo']\n")
    print(f"🍳 {WELCOME}\n")

    def empujar(resp: str) -> None:
        print(f"\n🍳 (check-in automatico): {resp}\n👤 > ", end="", flush=True)

    reloj = RelojSesion(cg, on_checkin=empujar)
    reloj.iniciar()
    try:
        while True:
            try:
                msg = input("👤 > ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            reloj.actividad()
            if msg.lower() in ("salir", "exit", "quit"):
                break
            if msg.lower() in ("demo", "/demo"):
                print(f"🍳 {cg.iniciar_demo_cocina()}\n")
                reloj.actividad()
                continue
            if msg.lower() == "estado":
                print(cg.estado.a_json())
                continue
            if not msg:
                continue
            print(f"🍳 ({cg.estado.fase_actual}): {cg.turno(msg)}\n")
            reloj.actividad()
    finally:
        reloj.detener()
        _guardar_memoria(cg, memory_path, mem)


def main() -> None:
    ap = argparse.ArgumentParser(description="Demo de ChefGraph.")
    ap.add_argument("--scenario", choices=list(ESCENARIOS), help="ejecuta un caso guionizado")
    ap.add_argument("--json", action="store_true", help="vuelca el JSON vivo final")
    ap.add_argument("--mock", action="store_true", help="fuerza el backend sin clave")
    ap.add_argument("--reloj", action="store_true", help="interactivo con reloj de fondo (Nivel 2)")
    ap.add_argument("--memory-path", help="memoria persistida entre sesiones (JSON local; p. ej. data/memory.local.json)")
    args = ap.parse_args()
    if args.mock:
        os.environ["LLM_PROVIDER"] = "mock"
    if args.scenario:
        ejecutar_escenario(args.scenario, args.json)
    elif args.reloj:
        interactivo_reloj(args.memory_path)
    else:
        interactivo(args.memory_path)


if __name__ == "__main__":
    main()
