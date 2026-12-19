"""Los 20 servos de config/servos.yaml y la conversión entre grados y «fracción».

La animación trabaja en **fracción** de cada servo, de -1 a 1:
  0 = neutro, +1 = max, -1 = min (la misma convención que el puente del gemelo).
Así una capa no necesita saber los grados reales de cada servo, y la calibración
(reto E1-2) cambia solo servos.yaml, no el código.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

RANGO_PROVISORIO = 45.0  # grados a cada lado del neutro mientras no haya calibración (igual que el editor)


@dataclass(frozen=True)
class Servo:
    nombre: str
    neutro: float
    minimo: float
    maximo: float
    vel_max_gps: float
    calibrado: bool

    def a_grados(self, frac: float) -> float:
        frac = max(-1.0, min(1.0, frac))
        if frac >= 0:
            return self.neutro + frac * (self.maximo - self.neutro)
        return self.neutro + frac * (self.neutro - self.minimo)

    def a_frac(self, grados: float) -> float:
        d = grados - self.neutro
        tramo = (self.maximo - self.neutro) if d >= 0 else (self.neutro - self.minimo)
        return max(-1.0, min(1.0, d / tramo if tramo else 0.0))


def cargar(ruta: str | Path) -> dict[str, Servo]:
    datos = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    servos: dict[str, Servo] = {}
    for nombre, s in datos["servos"].items():
        neutro = s.get("neutro") if s.get("neutro") is not None else 90.0
        minimo = s.get("min") if s.get("min") is not None else neutro - RANGO_PROVISORIO
        maximo = s.get("max") if s.get("max") is not None else neutro + RANGO_PROVISORIO
        servos[nombre] = Servo(
            nombre=nombre,
            neutro=float(neutro),
            minimo=float(minimo),
            maximo=float(maximo),
            vel_max_gps=float(s.get("vel_max_gps", 200)),
            calibrado=all(s.get(k) is not None for k in ("min", "max", "neutro")),
        )
    return servos
