"""Pruebas del modo simulador (ADR-0013) sin red, sin cámara y sin OpenCV: caras falsas y salida falsa."""

import pytest

from inmoov_borde import config
from inmoov_borde.animacion.capas import Boca
from inmoov_borde.sim import TEMA_ESTADO, Simulador
from inmoov_borde.vision.detector import Cara


class SalidaFalsa:
    def __init__(self):
        self.poses, self.mensajes = [], []

    def enviar(self, grados):
        self.poses.append(grados)

    def publicar(self, tema, datos, qos=0, retener=False):
        self.mensajes.append((tema, datos, qos, retener))

    def cerrar(self):
        pass


def nuevo():
    sim = Simulador(config.Ajustes(ANIM_SEMILLA=3), detector=None, salida=SalidaFalsa())
    sim.cliente = object()  # como si hubiera un navegador conectado
    return sim


def cara(x=-0.6, dist=0.8):
    return Cara(x=x, y=0.0, ancho=0.3, dist_m=dist, conf=0.9)


def test_cara_cercana_pasa_a_atencion_y_la_mira():
    sim = nuevo()
    r = sim.procesar([cara()], t=0.0)
    assert r["estado"] == "atencion" and r["objetivo"] is not None
    assert (TEMA_ESTADO, {"estado": "atencion"}, 1, True) in sim.salida.mensajes
    assert sim.micro.explorar is False
    for i in range(100):  # 2 s de animación con la cara a la izquierda de la imagen
        sim.procesar([cara()], t=i * 0.02)
        pose = sim.mezclador.objetivo(i * 0.02)
    assert pose["cuello_giro"] > 0.2  # gira a la izquierda del robot (visto en el gemelo)


def test_cara_lejana_no_despierta():
    sim = nuevo()
    r = sim.procesar([cara(dist=2.5)], t=0.0)
    assert r["estado"] == "reposo" and r["objetivo"] is None


def test_vuelve_a_reposo_tras_10_s_sin_caras():
    sim = nuevo()
    sim.procesar([cara()], t=0.0)
    assert sim.procesar([], t=9.0)["estado"] == "atencion"
    assert sim.procesar([], t=10.5)["estado"] == "reposo"
    assert sim.mirada.objetivo is None and sim.micro.explorar is True


def test_boca_sigue_el_volumen_rapido_y_cierra_sin_datos():
    b = Boca()
    b.muestra(0.0)
    b.nivel(0.8, 0.0)
    for i in range(1, 6):  # 0,1 s
        m = b.muestra(i * 0.02)
    assert m["mandibula"][0] > 0.75  # RF-08 pide < 0,1 s de desfase: la capa llega en menos de eso
    for i in range(6, 40):  # dejan de llegar niveles: a los 0,3 s cierra
        m = b.muestra(i * 0.02)
    assert m == {}


def test_texto_boca_mueve_la_mandibula():
    sim = nuevo()
    sim.texto('{"tipo":"boca","nivel":1.0}')
    t = sim.reloj()
    for i in range(10):
        pose = sim.mezclador.objetivo(t + i * 0.02)
    assert pose["mandibula"] == pytest.approx(1.0, abs=0.05)
    sim.texto("esto no es json")  # no se cae
