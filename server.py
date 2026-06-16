"""Nivel 3: servidor web en tiempo real para ChefGraph (FastAPI + WebSocket).

Cada sesion tiene su propia `ChefGraph` (persistida por `sid` para sobrevivir reconexiones) y una
tarea asincrona "reloj" que vigila el silencio durante la cocina activa y EMPUJA un check-in al
navegador cuando el usuario se queda callado en un paso critico. Es el mismo nucleo de evento de
silencio que el CLI (misma decision pura en `chefgraph/silence.py`).

Robustez:
  - Un error en un turno NO cierra la conexion: se registra y se avisa al usuario, se sigue.
  - Sesiones persistentes por `sid`: si el WebSocket se cae, el cliente reconecta y retoma el estado.
  - Reloj resiliente (un fallo transitorio no mata la tarea) con snapshot atomico, defecto seguro,
    freno por paso y guarda de actividad.
  - Envio protegido y cancelacion ordenada de la tarea al desconectar.

Ejecutar:
    pip install -r requirements.txt
    uvicorn server:app            # o:  python server.py
    # abrir http://127.0.0.1:8000

Voz (Nivel 3+): misma arquitectura sustituyendo el texto del WebSocket por audio + deteccion de
actividad de voz (VAD). "Silencio" pasa a ser N segundos sin habla -> mismo EVENTO_SILENCIO.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
import traceback
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from chefgraph.graph import ChefGraph
from chefgraph.prompts import WELCOME
from chefgraph.silence import SILENCIO_MAX_CHECKINS, debe_disparar
from chefgraph.state import EVENTO_SILENCIO

app = FastAPI(title="ChefGraph")
_INDEX = Path(__file__).resolve().parent / "web" / "index.html"

# Sesiones persistentes por sid (sobreviven a reconexiones del WebSocket).
SESIONES: dict[str, ChefGraph] = {}


@app.get("/")
async def index() -> HTMLResponse:
    return HTMLResponse(_INDEX.read_text(encoding="utf-8"))


async def _safe_send(sock: WebSocket, data: dict) -> bool:
    try:
        await sock.send_json(data)
        return True
    except Exception:
        return False


def _msg(tipo: str, cg: ChefGraph, texto: str) -> dict:
    """Payload del WebSocket: el texto del chef + un snapshot del estado vivo para pintar la barra lateral."""
    return {"tipo": tipo, "fase": cg.estado.fase_actual, "texto": texto, "estado": cg.snapshot_ui()}


@app.websocket("/ws")
async def ws(sock: WebSocket) -> None:
    await sock.accept()
    sid = sock.query_params.get("sid") or ""
    cg = SESIONES.get(sid)
    reanudada = cg is not None
    if cg is None:
        cg = ChefGraph()
        if sid:
            SESIONES[sid] = cg
    ultimo = time.monotonic()

    async def turno(msg: str) -> str:
        return await asyncio.to_thread(cg.turno, msg)

    async def reloj() -> None:
        nonlocal ultimo
        paso = None
        disparos = 0
        while True:
            try:
                await asyncio.sleep(1)
                snap = await asyncio.to_thread(cg.snapshot_silencio)
                if snap["fase"] != "cocina_activa":
                    ultimo = time.monotonic(); paso = None; disparos = 0
                    continue
                if snap["paso_id"] != paso:
                    paso = snap["paso_id"]; disparos = 0; ultimo = time.monotonic()
                    continue
                if not snap["critico"]:
                    ultimo = time.monotonic()
                    continue
                elapsed = time.monotonic() - ultimo
                if not debe_disparar(
                    fase=snap["fase"], ventana=snap["ventana"], critico=snap["critico"],
                    elapsed=elapsed, disparos=disparos, max_checkins=SILENCIO_MAX_CHECKINS,
                ):
                    continue
                marca = ultimo
                resp = await turno(EVENTO_SILENCIO)
                if ultimo != marca:  # el usuario escribio mientras se procesaba: descartar
                    continue
                ultimo = time.monotonic(); disparos += 1
                if resp and not await _safe_send(sock, _msg("checkin", cg, resp)):
                    return  # socket cerrado
            except asyncio.CancelledError:
                return
            except Exception:  # un fallo transitorio no debe matar el reloj
                traceback.print_exc()
                ultimo = time.monotonic()

    tarea = asyncio.create_task(reloj())
    try:
        if reanudada:
            await sock.send_json(_msg("sistema", cg, "Reconectado: seguimos donde estábamos."))
        else:
            await sock.send_json(_msg("chef", cg, WELCOME))
            await sock.send_json(_msg("sistema", cg, "Sugerencia: escribe «demo» para ver el check-in automático por silencio en ~5 s."))
        while True:
            try:
                msg = await sock.receive_text()
            except WebSocketDisconnect:
                break
            ultimo = time.monotonic()
            if msg.strip().lower() in ("demo", "/demo"):
                texto = await asyncio.to_thread(cg.iniciar_demo_cocina)
                ultimo = time.monotonic()
                if not await _safe_send(sock, _msg("chef", cg, texto)):
                    break
                continue
            try:
                resp = await turno(msg)
            except Exception:  # un error en un turno NO cierra la conexion
                traceback.print_exc()
                await _safe_send(sock, _msg("sistema", cg, "Ups, hubo un error procesando eso. Sigo aquí — prueba otra vez."))
                continue
            ultimo = time.monotonic()
            if not await _safe_send(sock, _msg("chef", cg, resp)):
                break
    finally:
        tarea.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await tarea


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)
