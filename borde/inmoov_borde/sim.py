"""Borde en modo simulador (ADR-0013): la cámara y la voz que suena llegan del navegador por WebSocket.

Es el mismo código que correrá en la Pi (YuNet, seguimiento, estados, mirada y mezclador), pero en un contenedor del
servidor: el navegador hace de cámara y de parlante del robot, y el gemelo muestra la cabeza.
Uso: `python -m inmoov_borde.sim` (variables en .env.ejemplo).

Protocolo del WebSocket `/ws/vision` (un navegador a la vez; si entra otro, el anterior se desconecta):
- navegador → borde, binario: un cuadro JPEG de 320×240, sin espejar. El navegador manda el siguiente cuando llega la
  respuesta, así nunca se acumulan cuadros atrasados.
- navegador → borde, texto: {"tipo":"boca","nivel":0.4}: volumen de la voz que está sonando (0–1), unas 30 veces por
  segundo. Con eso se mueve la mandíbula (RF-08).
- borde → navegador, texto: {"tipo":"vision","caras":[...],"objetivo":7,"estado":"atencion","ms":14.2}.
Mientras no hay un navegador conectado no publica poses: el gemelo queda libre para el editor o para un borde que
corra en un laptop.

Diferencia con la Pi: aquí la cámara no se mueve con la cabeza (es la del computador), así que la posición de la cara
en la imagen ya es la dirección absoluta. En la Pi habrá que sumarle el ángulo actual del cuello.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from http import HTTPStatus

from . import config
from .__main__ import armar
from .animacion.capas import Boca
from .animacion.mirada import AcopleParpados, Mirada, angulos_desde_imagen
from .estados import Atencion
from .vision.detector import Cara
from .vision.seguimiento import Seguidor

log = logging.getLogger("inmoov_borde.sim")
TEMA_ESTADO = "inmoov/estado"
TEMA_CARAS = "inmoov/vision/caras"
RUTA = "/ws/vision"
SALTO_PARPADEO_GRADOS = 33.0  # Evinger et al. 1994: el párpado se activa (EMG) en el 97 % de las sacadas > 33°


class Simulador:
    def __init__(self, aj: config.Ajustes, detector, salida) -> None:
        self.aj = aj
        self.detector = detector
        self.salida = salida
        self.mirada = Mirada()
        self.boca = Boca()
        self.mezclador, self.parpadeo, self.micro = armar(aj, extra=(self.mirada, AcopleParpados(), self.boca))
        self.seguidor = Seguidor()
        self.atencion = Atencion()
        self.cliente = None
        self._t0 = time.monotonic()
        self._ultimo_cuadro = -1e9
        self._ultimas_caras = -1e9

    def reloj(self) -> float:
        return time.monotonic() - self._t0

    # ------------------------------------------------------------------ lógica (se prueba sin red)
    def procesar(self, caras: list[Cara], t: float) -> dict:
        """Con las caras de un cuadro: elige a quién mirar, cambia de estado y apunta la mirada."""
        pista = self.seguidor.actualizar(caras, t)
        nuevo = self.atencion.actualizar(pista, t)
        if nuevo:
            log.info("Estado: %s", nuevo)
            self.salida.publicar(TEMA_ESTADO, {"estado": nuevo}, qos=1, retener=True)
        atento = self.atencion.estado == "atencion"
        self.micro.explorar = not atento
        if atento and pista is not None:
            az, el = angulos_desde_imagen(
                pista.cara.x, pista.cara.y, self.aj.CAMARA_HFOV_GRADOS, self.aj.CAMARA_VFOV_GRADOS
            )
            if self.mirada.mirar(az, el) > SALTO_PARPADEO_GRADOS:
                self.parpadeo.disparar(t)
        else:
            self.mirada.mirar(None)
        vistas = [
            {
                "track": p.id,
                "x": round(p.cara.x, 3),
                "y": round(p.cara.y, 3),
                "ancho": round(p.cara.ancho, 3),
                "dist_m": p.cara.dist_m,
                "conf": p.cara.conf,
            }
            for p in self.seguidor.pistas.values()
            if p.visto == t
        ]
        if self.cliente is not None and t - self._ultimas_caras >= 0.5:  # 2 Hz para el panel (ADR-0011)
            self._ultimas_caras = t
            self.salida.publicar(TEMA_CARAS, {"caras": vistas})
        objetivo = pista.id if (atento and pista is not None) else None
        return {"tipo": "vision", "caras": vistas, "objetivo": objetivo, "estado": self.atencion.estado}

    def texto(self, msg: str) -> None:
        try:
            d = json.loads(msg)
        except ValueError:
            log.warning("Mensaje de texto que no es JSON: %.60s", msg)
            return
        if d.get("tipo") == "boca":
            self.boca.nivel(float(d.get("nivel", 0.0)), self.reloj())

    def detectar(self, jpeg: bytes) -> list[Cara]:
        import cv2
        import numpy as np

        img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
        return [] if img is None else self.detector.detectar(img)

    # ------------------------------------------------------------------ red y lazo
    async def manejar(self, ws) -> None:
        if ws.request.path != RUTA:
            await ws.close(1008, f"Ruta desconocida; usa {RUTA}")
            return
        anterior, self.cliente = self.cliente, ws
        if anterior is not None:
            await anterior.close(4000, "Otro navegador tomó el control del robot")
        log.info("Navegador conectado")
        try:
            async for msg in ws:
                if isinstance(msg, bytes):
                    t_ini = time.perf_counter()
                    caras = await asyncio.to_thread(self.detectar, msg)  # YuNet suelta el GIL: el lazo sigue a 50 Hz
                    t = self.reloj()
                    self._ultimo_cuadro = t
                    resp = self.procesar(caras, t)
                    resp["ms"] = round((time.perf_counter() - t_ini) * 1000, 1)
                    await ws.send(json.dumps(resp, separators=(",", ":")))
                else:
                    self.texto(msg)
        finally:
            if self.cliente is ws:
                self.cliente = None
                self.mirada.mirar(None)
            log.info("Navegador desconectado")

    async def animar(self) -> None:
        dt = 1.0 / self.aj.ANIM_HZ
        cada = max(1, round(self.aj.ANIM_HZ / self.aj.POSE_HZ))
        siguiente = time.monotonic()
        n = 0
        while True:
            t = self.reloj()
            grados = self.mezclador.paso(t, dt)
            if self.cliente is not None and n % cada == 0:
                self.salida.enviar(grados)
            if n % self.aj.ANIM_HZ == 0 and t - self._ultimo_cuadro > 1.0:
                self.procesar([], t)  # sin cuadros (cámara apagada o sin navegador) cuenta como «sin caras»
            n += 1
            siguiente += dt
            espera = siguiente - time.monotonic()
            if espera < -0.5:
                siguiente = time.monotonic()
            await asyncio.sleep(max(0.0, espera))


def salud(conexion, pedido):
    """GET /salud responde «ok» (lo usa Docker para saber si está vivo); lo demás sigue al WebSocket."""
    if pedido.path == "/salud":
        return conexion.respond(HTTPStatus.OK, "ok\n")
    return None


async def principal() -> None:
    from websockets.asyncio.server import serve

    from .salida import SalidaGemelo
    from .vision.detector import Detector

    aj = config.cargar()
    logging.basicConfig(level=aj.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not aj.YUNET_MODELO.exists():
        raise SystemExit(
            f"Falta el modelo de caras {aj.YUNET_MODELO}: corre uv run python herramientas/bajar_modelos.py"
        )
    detector = Detector(aj.YUNET_MODELO, hfov_grados=aj.CAMARA_HFOV_GRADOS)
    salida = SalidaGemelo(aj.MQTT_HOST, aj.MQTT_PORT, client_id="inmoov-borde-sim")
    sim = Simulador(aj, detector, salida)
    logging.getLogger("websockets").setLevel(logging.WARNING)  # sin una línea por cada consulta de salud
    async with serve(sim.manejar, aj.SIM_HOST, aj.SIM_PUERTO, process_request=salud, max_size=2**20):
        log.info("Simulador: ws://%s:%d%s, MQTT %s:%d", aj.SIM_HOST, aj.SIM_PUERTO, RUTA, aj.MQTT_HOST, aj.MQTT_PORT)
        await sim.animar()


def main() -> None:
    try:
        asyncio.run(principal())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
