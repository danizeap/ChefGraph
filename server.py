"""Nivel 3: servidor web en tiempo real para ChefGraph (FastAPI + WebSocket).

Cada conexion tiene su propia sesion (`ChefGraph`) y una tarea asincrona "reloj" que vigila el
silencio durante la cocina activa y EMPUJA un check-in al navegador cuando el usuario se queda
callado en un paso critico — sin que el usuario tenga que escribir nada. Es el mismo nucleo de
evento de silencio que el CLI (misma decision pura en `chefgraph/silence.py`), con un driver
asincrono que puede notificar de forma proactiva.

Robustez (tras revision adversarial): snapshot atomico bajo lock, defecto seguro para ventana
ausente, freno por paso, guarda de actividad (descarta el check-in si el usuario escribio mientras
se procesaba), envio protegido y cancelacion ordenada de la tarea al desconectar.

Ejecutar:
    pip install -r requirements.txt
    uvicorn server:app            # o:  python server.py
    # abrir http://127.0.0.1:8000

Voz (Nivel 3+): misma arquitectura sustituyendo el texto del WebSocket por audio + deteccion de
actividad de voz (VAD). "Silencio" pasa a ser N segundos sin habla detectada -> mismo EVENTO_SILENCIO.
La logica del agente no cambia; solo cambia la fuente del evento.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from chefgraph.graph import ChefGraph
from chefgraph.silence import SILENCIO_MAX_CHECKINS, debe_disparar
from chefgraph.state import EVENTO_SILENCIO

app = FastAPI(title="ChefGraph")
_INDEX = Path(__file__).resolve().parent / "web" / "index.html"


@app.get("/")
async def index() -> HTMLResponse:
    return HTMLResponse(_INDEX.read_text(encoding="utf-8"))


@app.websocket("/ws")
async def ws(sock: WebSocket) -> None:
    await sock.accept()
    cg = ChefGraph()
    ultimo = time.monotonic()

    async def turno(msg: str) -> str:
        # El grafo es sincrono (LLM bloqueante); a un hilo para no bloquear el event loop.
        # El lock interno de ChefGraph serializa con cualquier otro turno.
        return await asyncio.to_thread(cg.turno, msg)

    async def reloj() -> None:
        nonlocal ultimo
        paso = None
        disparos = 0
        while True:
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
            if ultimo != marca:  # el usuario escribio mientras se procesaba: descartar el aviso
                continue
            ultimo = time.monotonic(); disparos += 1
            if resp:
                try:
                    await sock.send_json({"tipo": "checkin", "fase": snap["fase"], "texto": resp})
                except Exception:
                    return  # socket cerrado

    tarea = asyncio.create_task(reloj())
    try:
        await sock.send_json({"tipo": "sistema", "texto": "Conectado a ChefGraph. ¿Qué quieres cocinar?"})
        while True:
            msg = await sock.receive_text()
            ultimo = time.monotonic()
            resp = await turno(msg)
            ultimo = time.monotonic()
            await sock.send_json({"tipo": "chef", "fase": cg.estado.fase_actual, "texto": resp})
    except WebSocketDisconnect:
        pass
    finally:
        tarea.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await tarea


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)
