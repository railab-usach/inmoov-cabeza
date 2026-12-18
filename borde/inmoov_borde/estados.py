"""Estados que decide el borde (ADR-0011): `reposo` y `atencion` (RF-06.1).

- Pasa a `atencion` cuando hay una cara a menos de `dist_entrar_m`.
- Vuelve a `reposo` tras `espera_reposo_s` sin ver ninguna cara.
Los estados de la conversación (`escuchando`, `pensando`, `hablando`) los decide el servidor de voz.
"""

from __future__ import annotations

from dataclasses import dataclass

from .vision.seguimiento import Pista


@dataclass
class Atencion:
    dist_entrar_m: float = 1.5
    espera_reposo_s: float = 10.0
    estado: str = "reposo"
    _ultima_cara: float = -1e9

    def actualizar(self, pista: Pista | None, t: float) -> str | None:
        """Devuelve el estado nuevo si cambió; si no, None."""
        if pista is not None:
            self._ultima_cara = t
            if self.estado == "reposo" and pista.cara.dist_m < self.dist_entrar_m:
                self.estado = "atencion"
                return self.estado
        elif self.estado == "atencion" and t - self._ultima_cara >= self.espera_reposo_s:
            self.estado = "reposo"
            return self.estado
        return None
