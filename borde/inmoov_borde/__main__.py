"""Animación en reposo del borde: `uv run python -m inmoov_borde --duracion 60`.

El lazo de animación corre entero aquí (Pi o laptop): el servidor solo recibe la pose para dibujarla
(ADR-0011). Al terminar, informa parpadeos, CPU y RAM del proceso (proxy de RNF-04).
"""

from __future__ import annotations

import argparse
import json
import logging
import resource
import sys
import time
from pathlib import Path

from . import config, servos
from .animacion.capas import Capa, Expresion, Microsacadas, Parpadeo, Respiracion
from .animacion.mezclador import Mezclador
from .salida import SalidaGemelo, SalidaNula, SalidaRegistro

log = logging.getLogger("inmoov_borde")


def armar(
    aj: config.Ajustes, t0: float = 0.0, extra: tuple[Capa, ...] = ()
) -> tuple[Mezclador, Parpadeo, Microsacadas]:
    """Las capas de reposo; `extra` suma otras (la mirada y la boca en el simulador). El orden lo da la prioridad."""
    sv = servos.cargar(aj.SERVOS_YAML)
    s = aj.ANIM_SEMILLA
    parpadeo = Parpadeo(semilla=s, t0=t0)
    micro = Microsacadas(semilla=None if s is None else s + 1)
    resp = Respiracion(semilla=None if s is None else s + 2)
    return Mezclador(sv, [Expresion(), resp, micro, parpadeo, *extra]), parpadeo, micro


def ram_max_mb() -> float:
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / 1e6 if sys.platform == "darwin" else r / 1024  # macOS en bytes, Linux en kB


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--duracion", type=float, default=0, help="segundos; 0 = hasta Ctrl+C")
    ap.add_argument("--salida", choices=["gemelo", "registro", "nula"], help="pisa SALIDA_SERVOS")
    ap.add_argument("--registro", default="poses.jsonl", help="archivo de la salida «registro»")
    ap.add_argument("--informe", help="guarda el informe en JSON aquí")
    a = ap.parse_args(argv)

    aj = config.cargar()
    logging.basicConfig(level=aj.LOG_LEVEL, format="%(asctime)s %(levelname)s %(message)s")
    tipo = a.salida or aj.SALIDA_SERVOS
    if tipo == "serial":
        raise SystemExit("La salida «serial» llega con el firmware (hito H2). Usa gemelo, registro o nula.")
    salida = {
        "gemelo": lambda: SalidaGemelo(aj.MQTT_HOST, aj.MQTT_PORT),
        "registro": lambda: SalidaRegistro(a.registro),
        "nula": SalidaNula,
    }[tipo]()

    mezclador, parpadeo, micro = armar(aj)
    dt = 1.0 / aj.ANIM_HZ
    cada = max(1, round(aj.ANIM_HZ / aj.POSE_HZ))
    log.info("Animación en reposo: %d Hz, pose a %d Hz por «%s»", aj.ANIM_HZ, aj.ANIM_HZ // cada, tipo)

    inicio = time.monotonic()
    cpu0 = time.process_time()
    siguiente = inicio
    n = 0
    atraso_max = 0.0
    try:
        while True:
            t = time.monotonic() - inicio
            if a.duracion and t >= a.duracion:
                break
            grados = mezclador.paso(t, dt)
            if n % cada == 0:
                salida.enviar(grados)
            n += 1
            siguiente += dt
            espera = siguiente - time.monotonic()
            if espera > 0:
                time.sleep(espera)
            else:
                atraso_max = max(atraso_max, -espera)
                if -espera > 0.5:  # se quedó muy atrás (Pi suspendida, depurador): no intenta recuperar
                    siguiente = time.monotonic()
    except KeyboardInterrupt:
        pass
    finally:
        pared = time.monotonic() - inicio  # antes de cerrar la salida: desconectar MQTT tarda ~1 s
        cpu = time.process_time() - cpu0
        salida.cerrar()

    informe = {
        "segundos": round(pared, 2),
        "pasos": n,
        "hz_real": round(n / pared, 2) if pared else 0,
        "atraso_max_ms": round(atraso_max * 1000, 2),
        "parpadeos": len(parpadeo.inicios),
        "inicios_parpadeo_s": [round(x, 3) for x in parpadeo.inicios],
        "microsacadas": len(micro.saltos),
        "cpu_un_nucleo_pct": round(100 * cpu / pared, 2) if pared else 0,
        "ram_max_mb": round(ram_max_mb(), 1),
        "salida": tipo,
        "python": sys.version.split()[0],
        "plataforma": sys.platform,
    }
    log.info("Informe: %s", json.dumps({k: v for k, v in informe.items() if k != "inicios_parpadeo_s"}))
    if a.informe:
        Path(a.informe).write_text(json.dumps(informe, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
