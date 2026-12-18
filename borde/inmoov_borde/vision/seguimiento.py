"""Seguimiento simple de caras y elección de a quién mirar (RF-13).

- Cada cara nueva se asocia a la pista más cercana del cuadro anterior (por centro); si no hay ninguna cerca,
  nace una pista con número nuevo. Una pista que no se ve en `olvido_s` se borra.
- Se mira a la cara más cercana (menor dist_m), pero no se cambia de persona antes de `retencion_s` salvo que
  la actual desaparezca (RF-13: no saltar entre caras antes de 2 s).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .detector import Cara


@dataclass
class Pista:
    id: int
    cara: Cara
    visto: float


@dataclass
class Seguidor:
    radio: float = 0.35  # distancia máxima (en unidades de imagen) para considerar que es la misma cara
    olvido_s: float = 1.0
    retencion_s: float = 2.0
    pistas: dict[int, Pista] = field(default_factory=dict)
    objetivo: int | None = None
    _desde: float = 0.0
    _siguiente_id: int = 1

    def actualizar(self, caras: list[Cara], t: float) -> Pista | None:
        libres = dict(self.pistas)
        for c in sorted(caras, key=lambda c: -c.conf):
            mejor, d_mejor = None, self.radio
            for p in libres.values():
                d = math.hypot(c.x - p.cara.x, c.y - p.cara.y)
                if d < d_mejor:
                    mejor, d_mejor = p, d
            if mejor is not None:
                mejor.cara, mejor.visto = c, t
                libres.pop(mejor.id)
            else:
                self.pistas[self._siguiente_id] = Pista(self._siguiente_id, c, t)
                self._siguiente_id += 1
        for pid in [pid for pid, p in self.pistas.items() if t - p.visto > self.olvido_s]:
            del self.pistas[pid]
        return self._elegir(t)

    def _elegir(self, t: float) -> Pista | None:
        if not self.pistas:
            self.objetivo = None
            return None
        cercana = min(self.pistas.values(), key=lambda p: p.cara.dist_m)
        actual = self.pistas.get(self.objetivo) if self.objetivo is not None else None
        if actual is None or (cercana.id != actual.id and t - self._desde >= self.retencion_s):
            if actual is None or cercana.id != actual.id:
                self.objetivo, self._desde = cercana.id, t
            actual = cercana
        return actual
