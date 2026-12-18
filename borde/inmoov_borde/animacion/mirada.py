"""Mirada: ojos rápidos, cuello lento (reto E2-2, RF-06).

Trabaja en ángulos «del mundo» (azimut positivo = a la izquierda del robot, elevación positiva = arriba):
1. El objetivo llega en grados (de la cámara, ver `angulos_desde_imagen`).
2. El cuello lo sigue con un sistema de 2.º orden críticamente amortiguado (no se pasa de largo: RF-06.3) y con
   velocidad máxima. Si el objetivo está a menos de `zona_muerta` del cuello, el cuello no se mueve: lo cubren
   los ojos (así no tiembla con cada salto chico).
3. Los ojos apuntan a la diferencia objetivo - cuello (contra-rotan mientras el cuello llega, como el reflejo
   vestíbulo-ocular), dentro de su rango; lo que no alcanzan, lo tiene que cubrir el cuello.

Las equivalencias grados ↔ fracción salen del gemelo (factores del puente, 18 dic): son de las piezas impresas
sin calibrar y se ajustan en la cabeza real (E1-2).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .capas import Capa, Muestra

# Ángulo de cada pieza (grados) en fracción −1 y +1, leído del puente del gemelo el 18 dic (sus factores `inf` y
# `sup`). Son del modelo 3D, no de la cabeza real, y no son simétricos (el ojo izquierdo vertical va de −20° a +10°):
# se reemplazan al calibrar (E1-2). Sentidos vistos en el gemelo: ojo lateral + y giro + = a la izquierda del
# robot; ojo vertical + = arriba; cuello_adelante + = se inclina hacia delante (mira abajo).
RANGOS_GEMELO: dict[str, tuple[float, float]] = {
    "ojo_der_lateral": (-10.0, 10.0),
    "ojo_izq_lateral": (-10.0, 10.0),
    "ojo_der_vertical": (-15.0, 15.0),
    "ojo_izq_vertical": (-20.0, 10.0),
    "cuello_giro": (-50.0, 60.0),
    "cuello_adelante": (-20.0, 20.0),
    "parpado_der_sup": (-20.0, 15.0),  # − = baja (cierra), visto en el gemelo
    "parpado_izq_sup": (-15.0, 10.0),
}


def a_frac(angulo: float, rango: tuple[float, float]) -> float:
    """Grados de la pieza → fracción, con rango asimétrico: 0° = neutro, rango[1] = +1, rango[0] = −1."""
    inf, sup = rango
    f = angulo / sup if angulo >= 0 else -angulo / inf
    return max(-1.0, min(1.0, f))


def a_grados(frac: float, rango: tuple[float, float]) -> float:
    """Fracción → grados de la pieza (inversa de a_frac)."""
    inf, sup = rango
    return frac * sup if frac >= 0 else -frac * inf


@dataclass
class ParamMirada:
    rangos: dict[str, tuple[float, float]] = field(default_factory=lambda: dict(RANGOS_GEMELO))
    # cuello: 2.º orden críticamente amortiguado con frecuencia natural wn (rad/s) y velocidad máxima
    wn: float = 6.0  # llega al 95 % en ≈ 0,8 s (el iCub usa 0,75 s por omisión: iKinGazeCtrl, neckTrajTime)
    vel_max_gps: float = 60.0
    zona_muerta_grados: float = 4.0
    vuelta_al_centro_s: float = 3.0  # sin objetivo, vuelve al frente con esta constante de tiempo

    def alcance_ojos(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """Lo que alcanzan los DOS ojos a la vez: (lateral inf, sup) y (vertical inf, sup)."""
        r = self.rangos
        lat = (
            max(r["ojo_der_lateral"][0], r["ojo_izq_lateral"][0]),
            min(r["ojo_der_lateral"][1], r["ojo_izq_lateral"][1]),
        )
        ver = (
            max(r["ojo_der_vertical"][0], r["ojo_izq_vertical"][0]),
            min(r["ojo_der_vertical"][1], r["ojo_izq_vertical"][1]),
        )
        return lat, ver


def angulos_desde_imagen(
    x: float, y: float, hfov_grados: float = 60.0, vfov_grados: float = 45.0
) -> tuple[float, float]:
    """Coordenadas normalizadas de la imagen (contrato) → (azimut, elevación) en grados.

    Cámara fija mirando lo mismo que el robot (simulador): una cara en la izquierda de la imagen (x < 0) está a la
    izquierda del robot (azimut > 0). Con la cámara en la cabeza habrá que sumar el ángulo actual del cuello.
    """
    az = math.degrees(math.atan(-x * math.tan(math.radians(hfov_grados / 2))))
    el = math.degrees(math.atan(y * math.tan(math.radians(vfov_grados / 2))))
    return az, el


class Mirada(Capa):
    nombre = "mirada"
    prioridad = 30
    modo = "suma"

    def __init__(self, p: ParamMirada | None = None) -> None:
        self.p = p or ParamMirada()
        self.objetivo: tuple[float, float] | None = None
        self.meta = [0.0, 0.0]  # adónde va el cuello (con zona muerta)
        self.cuello = [0.0, 0.0]
        self.vel = [0.0, 0.0]
        self.ojos = [0.0, 0.0]
        self._t: float | None = None

    def mirar(self, az: float | None, el: float | None = 0.0) -> float:
        """Fija el objetivo (o None: vuelve al frente). Devuelve cuántos grados saltó el objetivo respecto del
        anterior (o de donde mira ahora, si no había): con más de 33° conviene parpadear (Evinger et al. 1994)."""
        antes = self.objetivo or (self.cuello[0] + self.ojos[0], self.cuello[1] + self.ojos[1])
        self.objetivo = None if az is None else (az, el or 0.0)
        if self.objetivo is None:
            return 0.0
        return math.hypot(self.objetivo[0] - antes[0], self.objetivo[1] - antes[1])

    def _paso_cuello(self, dt: float) -> None:
        p = self.p
        for i in range(2):
            a = p.wn * p.wn * (self.meta[i] - self.cuello[i]) - 2 * p.wn * self.vel[i]
            self.vel[i] = max(-p.vel_max_gps, min(p.vel_max_gps, self.vel[i] + a * dt))
            self.cuello[i] += self.vel[i] * dt

    def muestra(self, t: float, pose: dict[str, float] | None = None) -> Muestra:
        dt = 0.0 if self._t is None else max(0.0, t - self._t)
        self._t = t
        p = self.p
        if self.objetivo is None:
            k = 1 - math.exp(-dt / p.vuelta_al_centro_s) if dt else 0.0
            obj = (self.meta[0] * (1 - k), self.meta[1] * (1 - k))
        else:
            obj = self.objetivo
        for i in range(2):
            if abs(obj[i] - self.meta[i]) > p.zona_muerta_grados or self.objetivo is None:
                self.meta[i] = obj[i]
        self._paso_cuello(dt)
        alcance = p.alcance_ojos()
        self.ojos = [max(alcance[i][0], min(alcance[i][1], obj[i] - self.cuello[i])) for i in range(2)]
        r = p.rangos
        az_ojo, el_ojo = self.ojos
        return {
            "ojo_der_lateral": (a_frac(az_ojo, r["ojo_der_lateral"]), 1.0),
            "ojo_izq_lateral": (a_frac(az_ojo, r["ojo_izq_lateral"]), 1.0),
            "ojo_der_vertical": (a_frac(el_ojo, r["ojo_der_vertical"]), 1.0),
            "ojo_izq_vertical": (a_frac(el_ojo, r["ojo_izq_vertical"]), 1.0),
            "cuello_giro": (a_frac(self.cuello[0], r["cuello_giro"]), 1.0),
            # mirar arriba = inclinar hacia atrás, y cuello_adelante + es hacia delante
            "cuello_adelante": (a_frac(-self.cuello[1], r["cuello_adelante"]), 1.0),
        }


class AcopleParpados(Capa):
    """El párpado superior sigue la altura del ojo (Becker & Fuchs 1988): al mirar abajo baja casi igual que el ojo; al
    mirar arriba sube menos. Así el borde del párpado queda en el mismo lugar respecto de la pupila y la mirada hacia
    abajo no se ve «con los ojos pelados». Lee la altura de los ojos que ya mezclaron las capas anteriores.
    Las ganancias son valores de diseño (**no verificados**): el resumen del paper da la forma, no estos números."""

    nombre = "acople_parpados"
    prioridad = 40  # después de la mirada y las microsacadas; el parpadeo (90) manda sobre esto
    modo = "suma"

    def __init__(self, rangos: dict[str, tuple[float, float]] | None = None, abajo: float = 0.9, arriba: float = 0.5):
        self.rangos = rangos or dict(RANGOS_GEMELO)
        self.abajo, self.arriba = abajo, arriba

    def muestra(self, t: float, pose: dict[str, float] | None = None) -> Muestra:
        if not pose:
            return {}
        r = self.rangos
        salida: Muestra = {}
        for lado in ("der", "izq"):
            ojo = a_grados(pose.get(f"ojo_{lado}_vertical", 0.0), r[f"ojo_{lado}_vertical"])
            g = self.abajo if ojo < 0 else self.arriba
            salida[f"parpado_{lado}_sup"] = (a_frac(g * ojo, r[f"parpado_{lado}_sup"]), 1.0)
        return salida
