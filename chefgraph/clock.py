"""Reloj de sesion (Nivel 2): driver wall-clock de fondo para el silencio.

Un hilo daemon vigila cuanto tiempo lleva el usuario en silencio durante la cocina activa y, en
pasos criticos, inyecta un evento de silencio en el grafo y entrega el check-in por un callback.

Robustez (tras revision adversarial):
  - Lee el estado con un snapshot ATOMICO bajo el lock del grafo (no decide sobre estado a medio
    reasignar por un turno del usuario).
  - Defecto seguro: un paso critico sin ventana se vigila igualmente (no se queda sin supervision).
  - Freno por paso: como mucho `max_checkins` avisos seguidos en el mismo paso; se reinicia al
    cambiar de paso o con actividad real del usuario.
  - Guarda de actividad: si el usuario interactua mientras se procesa el check-in, se descarta.
  - Un fallo transitorio (red/LLM) NO mata el hilo: se registra y se sigue vigilando.
"""

from __future__ import annotations

import threading
import time
import traceback
from typing import Callable, Optional

from .silence import SILENCIO_MAX_CHECKINS, debe_disparar
from .state import EVENTO_SILENCIO


class RelojSesion:
    def __init__(
        self,
        cg,
        on_checkin: Callable[[str], None],
        intervalo: float = 1.0,
        max_checkins: int = SILENCIO_MAX_CHECKINS,
    ) -> None:
        self.cg = cg
        self.on_checkin = on_checkin
        self.intervalo = intervalo
        self.max_checkins = max_checkins
        self._ultimo = time.monotonic()
        self._disparos = 0
        self._paso: Optional[int] = None
        self._stop = threading.Event()
        self._hilo: Optional[threading.Thread] = None

    def actividad(self) -> None:
        """Marca interaccion del usuario: reinicia el contador de silencio y el freno."""
        self._ultimo = time.monotonic()
        self._disparos = 0

    def iniciar(self) -> None:
        self._hilo = threading.Thread(target=self._run, daemon=True)
        self._hilo.start()

    def detener(self) -> None:
        self._stop.set()
        if self._hilo is not None:
            self._hilo.join(timeout=2)

    def _run(self) -> None:
        while not self._stop.wait(self.intervalo):
            try:
                self._tick()
            except Exception:  # un fallo transitorio no debe matar el reloj de forma silenciosa
                traceback.print_exc()
                self._ultimo = time.monotonic()

    def _tick(self) -> None:
        snap = self.cg.snapshot_silencio()
        if snap["fase"] != "cocina_activa":
            self._ultimo = time.monotonic()
            self._paso = None
            self._disparos = 0
            return
        if snap["paso_id"] != self._paso:  # cambio de paso: reiniciar contador y freno
            self._paso = snap["paso_id"]
            self._disparos = 0
            self._ultimo = time.monotonic()
            return
        if not snap["critico"]:
            self._ultimo = time.monotonic()
            return
        elapsed = time.monotonic() - self._ultimo
        if not debe_disparar(
            fase=snap["fase"], ventana=snap["ventana"], critico=snap["critico"],
            elapsed=elapsed, disparos=self._disparos, max_checkins=self.max_checkins,
        ):
            return
        marca = self._ultimo
        resp = self.cg.turno(EVENTO_SILENCIO)
        if self._ultimo != marca:  # el usuario interactuo mientras se procesaba: descartar
            return
        self._ultimo = time.monotonic()
        self._disparos += 1
        if resp:
            self.on_checkin(resp)
