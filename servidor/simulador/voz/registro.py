"""Registro de cada turno en SQLite, sin nada de lo que se dijo (docs/montaje.md, ADR-0008).

Guarda qué ficha salió, con qué puntaje y cuánto demoró. No hay ninguna columna para el texto de la persona, a
propósito. Resumen a mano: python registro.py
"""

from __future__ import annotations

import os
import sqlite3
import statistics
import time
from dataclasses import asdict, dataclass, fields
from pathlib import Path

REGISTRO = Path(os.environ.get("REGISTRO_DIR", "/registro")) / "turnos.db"


@dataclass
class Turno:
    sesion: str
    turno: int
    hora: str = ""  # fecha y hora, sin minutos
    modo: str = ""
    libro: str = ""
    modelo: str = ""
    ruta: str = ""  # ficha, mas, aclarar, no_se, limite, repetir, seguir, modelo
    ficha_1: str | None = None
    puntaje_1: float = 0.0
    ficha_2: str | None = None
    puntaje_2: float = 0.0
    n_palabras: int = 0
    ms_voz: int | None = None  # desde que la persona calla hasta tener el texto y el fin de turno
    ms_busqueda: float | None = None
    ms_total: int | None = None  # desde que la persona calla hasta que el robot empieza a hablar
    interrumpida: int = 0


_COLUMNAS = [f.name for f in fields(Turno)]


def guardar(t: Turno, ruta: Path = REGISTRO) -> None:
    t.hora = t.hora or time.strftime("%Y-%m-%d %Hh")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(ruta, timeout=2) as db:
        db.execute(f"CREATE TABLE IF NOT EXISTS turnos ({', '.join(_COLUMNAS)})")
        db.execute(f"INSERT INTO turnos VALUES ({', '.join('?' * len(_COLUMNAS))})", list(asdict(t).values()))
    db.close()


def resumen(ruta: Path = REGISTRO) -> str:
    if not ruta.exists():
        return "Todavía no hay turnos registrados."
    with sqlite3.connect(f"file:{ruta}?mode=ro", uri=True) as db:
        filas = db.execute("SELECT ruta, ms_total, ms_voz, ms_busqueda FROM turnos").fetchall()
    db.close()
    lineas = [f"{len(filas)} turnos"]
    for r in sorted({f[0] for f in filas}):
        ms = sorted(f[1] for f in filas if f[0] == r and f[1])
        if ms:
            p90 = ms[min(len(ms) - 1, round(0.9 * len(ms)))]
            lineas.append(
                f"  {r}: {len(ms)} · mediana {statistics.median(ms) / 1000:.1f} s · 90 % bajo {p90 / 1000:.1f} s"
            )
        else:
            lineas.append(f"  {r}: {sum(f[0] == r for f in filas)} · sin tiempos")
    return "\n".join(lineas)


if __name__ == "__main__":
    print(resumen())
