"""Cuenta parpadeos escuchando inmoov/servos/pose, sin mirar el contador interno del mezclador (RF-03.1).

Uso:  uv run python herramientas/contar_parpadeos.py --host <broker> --puerto 1884 --segundos 60

Un parpadeo es cada vez que el párpado superior derecho pasa del 80 % de su recorrido hacia el cierre.
Imprime el número de parpadeos, los intervalos y su coeficiente de variación (irregularidad).
"""

from __future__ import annotations

import argparse
import itertools
import json
import statistics
import sys
import time
from pathlib import Path

import paho.mqtt.client as mqtt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inmoov_borde import servos
from inmoov_borde.animacion.capas import ParamParpadeo
from inmoov_borde.salida import TEMA_POSE

PARPADO = "parpado_der_sup"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--puerto", type=int, default=1884)
    ap.add_argument("--segundos", type=float, default=60)
    ap.add_argument("--salida", help="guarda el resultado en JSON")
    a = ap.parse_args()

    s = servos.cargar(Path(__file__).resolve().parents[2] / "config" / "servos.yaml")[PARPADO]
    sentido = ParamParpadeo().cierre[PARPADO]
    estado = {"cerrado": False, "t0": None, "mensajes": 0, "parpadeos": []}

    def recibir(_c, _u, msg) -> None:
        datos = json.loads(msg.payload)
        g = datos["grados"].get(PARPADO)
        if g is None:
            return
        ahora = time.monotonic()
        estado["t0"] = estado["t0"] or ahora
        estado["mensajes"] += 1
        cerrado = s.a_frac(g) * sentido > 0.8
        if cerrado and not estado["cerrado"]:
            estado["parpadeos"].append(round(ahora - estado["t0"], 3))
        estado["cerrado"] = cerrado

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="contar-parpadeos")
    c.on_message = recibir
    c.on_connect = lambda cl, *_: cl.subscribe(TEMA_POSE, qos=0)
    c.connect(a.host, a.puerto, keepalive=30)
    c.loop_start()
    fin = time.monotonic() + a.segundos
    while time.monotonic() < fin:
        time.sleep(0.2)
    c.loop_stop()

    p = estado["parpadeos"]
    iv = [b - x for x, b in itertools.pairwise(p)]
    res = {
        "segundos": a.segundos,
        "mensajes": estado["mensajes"],
        "hz_pose": round(estado["mensajes"] / a.segundos, 1),
        "parpadeos": len(p),
        "en_rango_rf03_1": 10 <= len(p) <= 20,
        "intervalo_medio_s": round(statistics.mean(iv), 2) if iv else None,
        "cv_intervalos": round(statistics.stdev(iv) / statistics.mean(iv), 2) if len(iv) > 1 else None,
        "inicios_s": p,
    }
    print(json.dumps(res, indent=2))
    if a.salida:
        Path(a.salida).write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
