"""Reloj de sesion (Nivel 2): driver wall-clock de fondo para el silencio.

Un hilo daemon vigila cuanto tiempo lleva el usuario en silencio durante la cocina activa.
Si supera la ventana del paso activo (`silencio_permitido_segundos`, derivada de `check_in_segundos`)
Y el paso es critico, inyecta un evento de silencio en el grafo y entrega el check-in resultante por
un callback. En pasos simples no molesta: reinicia el contador y deja al usuario tranquilo.

La decision de "molestar o no" es determinista (la toma el router ante el evento de silencio); aqui
solo se mide el tiempo real transcurrido con un reloj monotono.
"""

from __future__ import annotations

import threading
import time
from typing import Callable

from .state import EVENTO_SILENCIO


class RelojSesion:
    def __init__(self, cg, on_checkin: Callable[[str], None], intervalo: float = 1.0) -> None:
        self.cg = cg
        self.on_checkin = on_checkin
        self.intervalo = intervalo
        self._ultimo = time.monotonic()
        self._stop = threading.Event()
        self._hilo: threading.Thread | None = None

    def actividad(self) -> None:
        """Marca interaccion del usuario: reinicia el contador de silencio."""
        self._ultimo = time.monotonic()

    def iniciar(self) -> None:
        self._hilo = threading.Thread(target=self._run, daemon=True)
        self._hilo.start()

    def detener(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.wait(self.intervalo):
            e = self.cg.estado
            if e.fase_actual != "cocina_activa":
                self._ultimo = time.monotonic()
                continue
            ventana = e.estado_cocina.silencio_permitido_segundos
            critico = (e.estado_cocina.criticidad_paso or "").lower() == "alta"
            # Solo molesta en pasos criticos con ventana definida; en lo demas, deja en paz.
            if not ventana or not critico:
                self._ultimo = time.monotonic()
                continue
            if time.monotonic() - self._ultimo >= ventana:
                resp = self.cg.turno(EVENTO_SILENCIO)
                self._ultimo = time.monotonic()
                if resp:
                    self.on_checkin(resp)
