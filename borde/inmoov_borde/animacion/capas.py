"""Capas de la animación en reposo (reto E1-4, RF-03).

Cada capa entrega, en cada paso, un dict  servo → (valor, peso)  en fracción (-1 a 1, ver servos.py):
- Capa «suma»: el valor se suma a lo que ya hay (respiración, microsacadas). Es un desvío chico.
- Capa «fija»: el valor reemplaza lo que hay, mezclado por el peso (0 = no toca, 1 = manda). El parpadeo
  es «fija» con prioridad alta: durante el parpadeo manda en los párpados aunque haya una expresión.

Todas las capas usan su propio generador aleatorio con semilla, para que las pruebas se repitan igual.
Las cifras por defecto y su fuente están en docs/estado-del-arte/animacion-en-reposo.md.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

Muestra = dict[str, tuple[float, float]]  # servo → (valor en fracción, peso 0–1)


class Capa:
    nombre = "capa"
    prioridad = 0  # menor se aplica primero; la mayor queda arriba
    modo = "suma"  # "suma" o "fija"

    def muestra(self, t: float, pose: dict[str, float] | None = None) -> Muestra:
        """t en segundos desde el arranque; pose = lo que llevan mezclado las capas de menor prioridad (solo leer)."""
        raise NotImplementedError


# ---------------------------------------------------------------- expresión base
class Expresion(Capa):
    """Pose base (por ahora neutro). E1-5 la cambia con `ir_a` desde inmoov/expresion."""

    nombre = "expresion"
    prioridad = 0
    modo = "fija"

    def __init__(self) -> None:
        self.origen: dict[str, float] = {}
        self.destino: dict[str, float] = {}
        self.t0 = 0.0
        self.dur = 0.0

    def ir_a(self, pose: dict[str, float], t: float, dur_s: float = 0.5) -> None:
        self.origen = {k: self._valor(k, t) for k in set(pose) | set(self.destino)}
        self.destino = dict(pose)
        self.t0, self.dur = t, max(dur_s, 1e-3)

    def _valor(self, k: str, t: float) -> float:
        a = min(1.0, max(0.0, (t - self.t0) / self.dur)) if self.dur else 1.0
        s = a * a * (3 - 2 * a)  # suavizado «smoothstep»: parte y llega sin tirón
        o, d = self.origen.get(k, 0.0), self.destino.get(k, 0.0)
        return o + (d - o) * s

    def muestra(self, t: float, pose: dict[str, float] | None = None) -> Muestra:
        return {k: (self._valor(k, t), 1.0) for k in set(self.destino) | set(self.origen)}


# ---------------------------------------------------------------- parpadeo
@dataclass
class ParamParpadeo:
    # Intervalo entre parpadeos: log-normal (fuente en el estado del arte). Con mediana 3,9 s y sigma 0,4
    # salen ~15 por minuto; en 2000 corridas de 60 s, el 99,8 % cae dentro de los 10–20 de RF-03.1.
    mediana_s: float = 3.9
    sigma: float = 0.4
    minimo_s: float = 0.8  # nadie parpadea dos veces seguidas en menos de esto (salvo el doble)
    maximo_s: float = 10.0
    prob_doble: float = 0.05  # a veces sale un parpadeo doble
    # Forma: Kwon et al. 2013, texto completo: cierra en ≈110 ms, queda cerrado 58 ± 4 ms y vuelve al 97 % abierto
    # a los 299 ± 8 ms del inicio; la cola lenta final (273 ± 23 ms) no se ve en un servo y se omite. Con apertura
    # de 160 ms y frenado cuadrático, el 97 % llega a los ~302 ms. Un MG90S a 600 °/s (ficha TowerPro, 4,8 V)
    # cierra 60° en 100 ms: cabe si el recorrido del párpado es ≤ 60°.
    cierre_ms: float = 110.0  # cerrar es más rápido que abrir
    cerrado_ms: float = 60.0
    apertura_ms: float = 160.0
    # Hacia dónde cierra cada párpado (fracción). Visto en el gemelo el 18 dic: los cuatro cierran hacia `min`
    # (el superior baja y el inferior sube) y abren hacia `max`; con el inferior a -0,5 queda una rendija con la
    # pupila a la vista, así que van los dos a -1. En la cabeza real: pendiente del issue #4 (sentido y topes).
    cierre: dict[str, float] = field(
        default_factory=lambda: {
            "parpado_der_sup": -1.0,
            "parpado_izq_sup": -1.0,
            "parpado_der_inf": -1.0,
            "parpado_izq_inf": -1.0,
        }
    )


class Parpadeo(Capa):
    nombre = "parpadeo"
    prioridad = 90
    modo = "fija"

    def __init__(self, p: ParamParpadeo | None = None, semilla: int | None = None, t0: float = 0.0) -> None:
        self.p = p or ParamParpadeo()
        self.rng = random.Random(semilla)
        self.inicios: list[float] = []  # cuándo empezó cada parpadeo (para medir RF-03.1)
        self._proximo = t0 + self._intervalo() * self.rng.random()  # el primero cae antes
        self._actual: float | None = None

    def _intervalo(self) -> float:
        p = self.p
        x = self.rng.lognormvariate(math.log(p.mediana_s), p.sigma)
        return min(p.maximo_s, max(p.minimo_s, x))

    def _dur(self) -> float:
        p = self.p
        return (p.cierre_ms + p.cerrado_ms + p.apertura_ms) / 1000.0

    def _cierre(self, s: float) -> float:
        """Cuánto está cerrado (0 abierto, 1 cerrado) a los s segundos del inicio."""
        p = self.p
        c, h, a = p.cierre_ms / 1000, p.cerrado_ms / 1000, p.apertura_ms / 1000
        if s < 0 or s >= c + h + a:
            return 0.0
        if s < c:
            x = s / c
            return x * x  # acelera al cerrar
        if s < c + h:
            return 1.0
        x = (s - c - h) / a
        return 1.0 - x * (2 - x)  # frena al abrir

    def disparar(self, t: float) -> bool:
        """Parpadeo que acompaña a un cambio grande de mirada (Evinger et al. 1994: en el 97 % de los cambios de más
        de 33°). Parte en el próximo paso salvo que ya esté parpadeando, y el próximo espontáneo se sortea desde ahí,
        así la tasa de reposo casi no sube."""
        if self._actual is not None:
            return False
        self._proximo = min(self._proximo, t)
        return True

    def muestra(self, t: float, pose: dict[str, float] | None = None) -> Muestra:
        if self._actual is None and t >= self._proximo:
            self._actual = t
            self.inicios.append(t)
            doble = self.rng.random() < self.p.prob_doble
            self._proximo = t + (self._dur() + 0.06 if doble else self._intervalo())
        peso = 0.0
        if self._actual is not None:
            peso = self._cierre(t - self._actual)
            if t - self._actual >= self._dur():
                self._actual = None
        return {servo: (valor, peso) for servo, valor in self.p.cierre.items()}


# ---------------------------------------------------------------- microsacadas
@dataclass
class ParamMicrosacadas:
    # Saltos chicos de fijación. Un humano hace microsacadas de <1° cada ~0,5–1 s, pero un MG90S no
    # resuelve <1° de forma visible, así que se escalan a «sacadas de fijación» de pocos grados.
    intervalo_medio_s: float = 1.1
    amp_lateral: float = 0.10  # fracción del rango (≈4,5° con el rango provisorio de ±45°)
    amp_vertical: float = 0.06
    # Cada tanto, una mirada de exploración más grande que vuelve al centro.
    prob_exploracion: float = 0.12
    amp_exploracion: float = 0.35
    vuelta_s: tuple[float, float] = (1.0, 2.5)  # cuánto se queda mirando antes de volver


class Microsacadas(Capa):
    nombre = "microsacadas"
    prioridad = 20
    modo = "suma"

    def __init__(self, p: ParamMicrosacadas | None = None, semilla: int | None = None) -> None:
        self.p = p or ParamMicrosacadas()
        self.rng = random.Random(semilla)
        self.x = 0.0  # lateral
        self.y = 0.0  # vertical
        self.centro = (0.0, 0.0)
        self._fin_exploracion = 0.0
        self._proximo = 0.0
        self.saltos: list[float] = []
        # Con alguien al frente (estado «atencion») no explora: solo los saltos chicos de fijación.
        self.explorar = True

    def muestra(self, t: float, pose: dict[str, float] | None = None) -> Muestra:
        p = self.p
        if self.centro != (0.0, 0.0) and (t >= self._fin_exploracion or not self.explorar):
            self.x -= self.centro[0]  # vuelve al centro altiro, sin esperar el próximo salto
            self.y -= self.centro[1]
            self.centro = (0.0, 0.0)
        if t >= self._proximo:
            self.saltos.append(t)
            if self.rng.random() < p.prob_exploracion and self.explorar:
                self.centro = (
                    self.rng.uniform(-p.amp_exploracion, p.amp_exploracion),
                    self.rng.uniform(-p.amp_exploracion, p.amp_exploracion) * 0.5,
                )
                self._fin_exploracion = t + self.rng.uniform(*p.vuelta_s)
            cx, cy = self.centro
            self.x = cx + self.rng.uniform(-p.amp_lateral, p.amp_lateral)
            self.y = cy + self.rng.uniform(-p.amp_vertical, p.amp_vertical)
            # intervalo gamma (k=2): irregular pero sin saltos pegados
            self._proximo = t + max(0.25, self.rng.gammavariate(2.0, p.intervalo_medio_s / 2.0))
        # Los dos ojos se mueven juntos (movimiento conjugado).
        return {
            "ojo_der_lateral": (self.x, 1.0),
            "ojo_izq_lateral": (self.x, 1.0),
            "ojo_der_vertical": (self.y, 1.0),
            "ojo_izq_vertical": (self.y, 1.0),
        }


# ---------------------------------------------------------------- respiración y deriva del cuello
@dataclass
class ParamRespiracion:
    rpm: float = 14.0  # respiraciones por minuto en reposo (adulto: 12–20)
    variacion_rpm: float = 1.5  # el ritmo cambia despacio (Ornstein-Uhlenbeck)
    amp: float = 0.06  # fracción de cuello_adelante (≈2,7° de mando con ±45°)
    fraccion_inspiracion: float = 0.4  # inspirar dura menos que espirar
    deriva_sigma: float = 0.04  # deriva lenta del giro y la inclinación del cuello
    deriva_tau_s: float = 6.0


class OU:
    """Ruido de Ornstein-Uhlenbeck: un paseo al azar que vuelve a su media (barato: una suma por paso)."""

    def __init__(self, sigma: float, tau_s: float, rng: random.Random) -> None:
        self.sigma, self.tau, self.rng, self.x = sigma, tau_s, rng, 0.0

    def paso(self, dt: float) -> float:
        if dt <= 0:
            return self.x
        a = math.exp(-dt / self.tau)
        self.x = a * self.x + self.sigma * math.sqrt(1 - a * a) * self.rng.gauss(0.0, 1.0)
        return self.x


class Respiracion(Capa):
    nombre = "respiracion"
    prioridad = 10
    modo = "suma"

    def __init__(self, p: ParamRespiracion | None = None, semilla: int | None = None) -> None:
        self.p = p or ParamRespiracion()
        rng = random.Random(semilla)
        self.ritmo = OU(self.p.variacion_rpm, 20.0, rng)
        self.giro = OU(self.p.deriva_sigma, self.p.deriva_tau_s, rng)
        self.lado = OU(self.p.deriva_sigma * 0.5, self.p.deriva_tau_s, rng)
        self.fase = 0.0
        self._t: float | None = None

    def _onda(self, fase: float) -> float:
        """Una respiración, de 0 a 1 y de vuelta, con inspiración más corta que la espiración."""
        fi = self.p.fraccion_inspiracion
        f = fase % 1.0
        if f < fi:
            return 0.5 - 0.5 * math.cos(math.pi * f / fi)
        return 0.5 + 0.5 * math.cos(math.pi * (f - fi) / (1 - fi))

    def muestra(self, t: float, pose: dict[str, float] | None = None) -> Muestra:
        dt = 0.0 if self._t is None else t - self._t
        self._t = t
        rpm = max(6.0, self.p.rpm + self.ritmo.paso(dt))
        self.fase += dt * rpm / 60.0
        r = self.p.amp * (self._onda(self.fase) - 0.5) * 2  # de -amp a +amp
        lado = self.lado.paso(dt)
        return {
            "cuello_adelante": (r, 1.0),
            "cuello_giro": (self.giro.paso(dt), 1.0),
            # Pistones laterales: para ladear, uno sube y el otro baja (Vicente, 18 dic), así que van opuestos.
            # Visto en el gemelo el 18 dic: valores opuestos ladean la cabeza; iguales se anulan (el puente
            # promedia izq con der, que tiene signo -1). En la cabeza real: issue #6.
            "cuello_izq": (lado, 1.0),
            "cuello_der": (-lado, 1.0),
        }


# ---------------------------------------------------------------- boca (E3-5, RF-08)
@dataclass
class ParamBoca:
    # La mandíbula sigue el volumen de la voz que suena (0 = cerrada, 1 = abierta del todo). Abre rápido y cierra un
    # poco más lento para no tiritar entre sílabas. Valores de partida, **no verificados** con la cabeza real.
    subida_s: float = 0.03
    bajada_s: float = 0.08
    sin_datos_s: float = 0.3  # si dejan de llegar niveles (se cortó el audio o la red), cierra


class Boca(Capa):
    nombre = "boca"
    prioridad = 50  # sobre la expresión y bajo el parpadeo
    modo = "fija"

    def __init__(self, p: ParamBoca | None = None) -> None:
        self.p = p or ParamBoca()
        self.valor = 0.0
        self._objetivo = 0.0
        self._ultimo = -1e9
        self._t: float | None = None

    def nivel(self, x: float, t: float) -> None:
        """Llega el volumen actual de la voz (0–1) en el reloj del mezclador."""
        self._objetivo = max(0.0, min(1.0, x))
        self._ultimo = t

    def muestra(self, t: float, pose: dict[str, float] | None = None) -> Muestra:
        dt = 0.0 if self._t is None else max(0.0, t - self._t)
        self._t = t
        obj = self._objetivo if t - self._ultimo < self.p.sin_datos_s else 0.0
        tau = self.p.subida_s if obj > self.valor else self.p.bajada_s
        self.valor += (obj - self.valor) * (1.0 - math.exp(-dt / tau)) if dt else 0.0
        if obj == 0.0 and self.valor < 0.01:
            self.valor = 0.0
            return {}  # callada: la mandíbula la decide la expresión
        return {"mandibula": (self.valor, 1.0)}
