"""Decision pura del check-in por silencio (unica fuente de verdad de los 3 drivers wall-clock).

Centralizar aqui evita divergencias entre CLI (Nivel 1), reloj (Nivel 2) y servidor (Nivel 3),
y hace la logica testeable sin hilos ni tiempo real.
"""

from __future__ import annotations

from typing import Optional

# Si un paso critico no tiene ventana definida, se vigila con este defecto seguro
# (comportamiento "critico-seguro" exigido por la spec, en vez de dejarlo sin vigilancia).
SILENCIO_DEFECTO_SEG = 45
# Cuantos check-ins seguidos como maximo en el MISMO paso antes de dejar de insistir.
SILENCIO_MAX_CHECKINS = 3


def ventana_efectiva(ventana: Optional[int], critico: bool) -> Optional[int]:
    """Ventana real a vigilar: None en pasos simples; en criticos, la del paso o el defecto seguro."""
    if not critico:
        return None
    return ventana if (ventana and ventana > 0) else SILENCIO_DEFECTO_SEG


def debe_disparar(
    *,
    fase: str,
    ventana: Optional[int],
    critico: bool,
    elapsed: float,
    disparos: int,
    max_checkins: int = SILENCIO_MAX_CHECKINS,
) -> bool:
    """¿Debe dispararse un check-in por silencio ahora?

    Solo en cocina activa, en pasos criticos, si no se ha superado el freno y el tiempo en
    silencio supera la ventana efectiva (con defecto seguro si la ventana falta).
    """
    if fase != "cocina_activa" or not critico:
        return False
    if disparos >= max_checkins:
        return False
    v = ventana_efectiva(ventana, critico)
    return v is not None and elapsed >= v
