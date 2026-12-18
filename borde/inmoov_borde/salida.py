"""Salidas de la pose (ADR-0012): el mismo código mueve el gemelo o los servos según SALIDA_SERVOS.

- gemelo:   publica {"v":1,"t":ms,"grados":{...}} en inmoov/servos/pose (contrato MQTT), QoS 0.
- registro: escribe una línea JSON por pose en un archivo (pruebas sin red).
- serial:   el Uno (ADR-0006); se escribe con el firmware (H2). Hoy no existe.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Protocol

TEMA_POSE = "inmoov/servos/pose"
log = logging.getLogger(__name__)


def mensaje_pose(grados: dict[str, float], t_ms: int | None = None) -> str:
    t_ms = int(time.time() * 1000) if t_ms is None else t_ms
    return json.dumps({"v": 1, "t": t_ms, "grados": {n: round(g, 2) for n, g in grados.items()}}, separators=(",", ":"))


class Salida(Protocol):
    def enviar(self, grados: dict[str, float]) -> None: ...
    def cerrar(self) -> None: ...


class SalidaGemelo:
    def __init__(self, host: str, puerto: int, client_id: str = "inmoov-borde-animacion") -> None:
        import paho.mqtt.client as mqtt

        # Dos programas con el mismo client_id se echan uno al otro del broker: el simulador usa otro.
        self.cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
        # Si la red se corta, la animación sigue en la Pi y paho reconecta solo (RNF-03, ADR-0011).
        self.cliente.reconnect_delay_set(min_delay=1, max_delay=10)
        self.cliente.connect_async(host, puerto, keepalive=30)
        self.cliente.loop_start()

    def enviar(self, grados: dict[str, float]) -> None:
        self.cliente.publish(TEMA_POSE, mensaje_pose(grados), qos=0)  # sin conexión, se descarta: no se acumula

    def publicar(self, tema: str, datos: dict, qos: int = 0, retener: bool = False) -> None:
        """Otros temas del contrato MQTT (estado, caras), con `v` y `t` agregados."""
        carga = {"v": 1, "t": int(time.time() * 1000), **datos}
        self.cliente.publish(tema, json.dumps(carga, separators=(",", ":")), qos=qos, retain=retener)

    def cerrar(self) -> None:
        self.cliente.loop_stop()
        self.cliente.disconnect()


class SalidaRegistro:
    def __init__(self, ruta: str | Path) -> None:
        self.f = open(ruta, "w", encoding="utf-8")  # noqa: SIM115

    def enviar(self, grados: dict[str, float]) -> None:
        self.f.write(mensaje_pose(grados) + "\n")

    def cerrar(self) -> None:
        self.f.close()


class SalidaNula:
    def enviar(self, grados: dict[str, float]) -> None:
        pass

    def cerrar(self) -> None:
        pass
