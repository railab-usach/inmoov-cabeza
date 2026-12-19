"""Mezclador de animación por capas (reto E1-4).

En cada paso (50 Hz):
1. Parte de la pose neutra (fracción 0 en todos los servos).
2. Aplica las capas de menor a mayor prioridad:
   - «fija»:  pose = (1 - peso)·pose + peso·valor
   - «suma»:  pose = pose + peso·valor
3. Recorta a [-1, 1] (nunca pide más allá de min/max de servos.yaml).
4. Pasa a grados y limita la velocidad de cada servo a su vel_max_gps (sin tirones, RNF-02).
"""

from __future__ import annotations

from ..servos import Servo
from .capas import Capa


class Mezclador:
    def __init__(self, servos: dict[str, Servo], capas: list[Capa]) -> None:
        self.servos = servos
        self.capas = sorted(capas, key=lambda c: c.prioridad)
        self.grados = {n: s.neutro for n, s in servos.items()}  # lo último que se mandó

    def objetivo(self, t: float) -> dict[str, float]:
        """La pose que piden las capas, en fracción, antes de limitar la velocidad."""
        pose = dict.fromkeys(self.servos, 0.0)
        for capa in self.capas:
            for servo, (valor, peso) in capa.muestra(t, pose).items():
                if servo not in pose or peso <= 0.0:
                    continue
                if capa.modo == "fija":
                    pose[servo] = (1.0 - peso) * pose[servo] + peso * valor
                else:
                    pose[servo] += peso * valor
        return {n: max(-1.0, min(1.0, f)) for n, f in pose.items()}

    def paso(self, t: float, dt: float) -> dict[str, float]:
        """Avanza un paso de dt segundos y devuelve los grados de mando de cada servo."""
        for n, frac in self.objetivo(t).items():
            s = self.servos[n]
            deseado = s.a_grados(frac)
            maximo = s.vel_max_gps * dt
            actual = self.grados[n]
            self.grados[n] = actual + max(-maximo, min(maximo, deseado - actual))
        return dict(self.grados)
