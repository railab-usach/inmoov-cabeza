"""Pruebas del mezclador E1-4: se simulan 60 s sin reloj real ni red."""

import itertools
import json
import statistics
from pathlib import Path

import pytest

from inmoov_borde import servos
from inmoov_borde.animacion.capas import Expresion, Microsacadas, Parpadeo, Respiracion
from inmoov_borde.animacion.mezclador import Mezclador
from inmoov_borde.salida import mensaje_pose

YAML = Path(__file__).resolve().parents[2] / "config" / "servos.yaml"
DT = 1 / 50


@pytest.fixture
def sv():
    return servos.cargar(YAML)


def simular(mezclador, segundos=60.0):
    poses = []
    for i in range(int(segundos / DT)):
        poses.append(mezclador.paso(i * DT, DT))
    return poses


@pytest.mark.parametrize("semilla", range(20))
def test_rf03_1_entre_10_y_20_parpadeos_irregulares(sv, semilla):
    p = Parpadeo(semilla=semilla)
    simular(Mezclador(sv, [Expresion(), p]))
    assert 10 <= len(p.inicios) <= 20
    intervalos = [b - a for a, b in itertools.pairwise(p.inicios)]
    cv = statistics.stdev(intervalos) / statistics.mean(intervalos)
    assert cv > 0.25  # irregulares: un metrónomo tendría cv = 0


def test_parpadeo_se_ve_en_los_parpados(sv):
    """Contado desde la pose (como lo vería el gemelo), no desde el contador interno."""
    p = Parpadeo(semilla=3)
    poses = simular(Mezclador(sv, [Expresion(), p]))
    s = sv["parpado_der_sup"]
    cerrado = [s.a_frac(g["parpado_der_sup"]) < -0.8 for g in poses]
    flancos = sum(1 for a, b in itertools.pairwise(cerrado) if b and not a)
    assert flancos == len(p.inicios)


def test_parpadeo_manda_sobre_la_expresion(sv):
    e = Expresion()
    e.ir_a({"parpado_der_sup": 0.8}, t=0, dur_s=0.01)
    p = Parpadeo(semilla=1)
    m = Mezclador(sv, [p, e])  # el orden de la lista no importa: manda la prioridad
    p._proximo = 1.0
    assert m.objetivo(0.5)["parpado_der_sup"] == pytest.approx(0.8)
    m.objetivo(1.0)  # aquí parte el parpadeo
    assert m.objetivo(1.0 + 0.14)["parpado_der_sup"] == pytest.approx(-1.0)  # cerrado
    assert m.objetivo(1.0 + 0.6)["parpado_der_sup"] == pytest.approx(0.8)  # vuelve a la expresión


def test_nunca_sale_de_los_limites_ni_pasa_la_velocidad(sv):
    capas = [Expresion(), Respiracion(semilla=1), Microsacadas(semilla=2), Parpadeo(semilla=3)]
    poses = simular(Mezclador(sv, capas))
    for n, s in sv.items():
        serie = [g[n] for g in poses]
        assert min(serie) >= s.minimo - 1e-9 and max(serie) <= s.maximo + 1e-9
        saltos = [abs(b - a) for a, b in itertools.pairwise(serie)]
        assert max(saltos) <= s.vel_max_gps * DT + 1e-9


def test_microsacadas_chicas_y_conjugadas(sv):
    m = Microsacadas(semilla=5)
    poses = simular(Mezclador(sv, [Expresion(), m]))
    assert 30 <= len(m.saltos) <= 90  # ~1 por segundo
    for g in poses:
        assert g["ojo_der_lateral"] == g["ojo_izq_lateral"]


def test_respiracion_ritmo_humano(sv):
    r = Respiracion(semilla=7)
    poses = simular(Mezclador(sv, [Expresion(), r]))
    s = sv["cuello_adelante"]
    serie = [s.a_frac(g["cuello_adelante"]) for g in poses]
    cruces = sum(1 for a, b in itertools.pairwise(serie) if a < 0 <= b)
    assert 9 <= cruces <= 20  # 12–20 respiraciones por minuto, con margen por la variación
    assert max(abs(x) for x in serie) <= r.p.amp + 1e-9


def test_mensaje_cumple_el_contrato():
    m = json.loads(mensaje_pose({"mandibula": 95.123}, t_ms=1))
    assert m == {"v": 1, "t": 1, "grados": {"mandibula": 95.12}}


def test_parpadeo_cierra_los_cuatro_hacia_min(sv):
    """Sentido visto en el gemelo el 18 dic: min cierra los cuatro párpados (superior e inferior)."""
    p = Parpadeo(semilla=1)
    m = Mezclador(sv, [Expresion(), p])
    p._proximo = 1.0
    m.objetivo(1.0)
    pose = m.objetivo(1.0 + 0.14)  # en la fase cerrada (110–170 ms)
    for n in ("parpado_der_sup", "parpado_izq_sup", "parpado_der_inf", "parpado_izq_inf"):
        assert pose[n] == pytest.approx(-1.0)


def test_apertura_como_kwon_2013():
    """97 % abierto a los ~300 ms del inicio (Kwon et al. 2013: 299 ± 8 ms)."""
    p = Parpadeo(semilla=1)
    assert p._cierre(0.299) == pytest.approx(0.03, abs=0.02)
    assert p._cierre(0.14) == 1.0


def test_pistones_opuestos_para_ladear(sv):
    """En el gemelo, cuello_izq y cuello_der iguales se anulan; opuestos ladean la cabeza (visto el 18 dic)."""
    r = Respiracion(semilla=4)
    for i in range(500):
        mu = r.muestra(i * DT)
        assert mu["cuello_izq"][0] == pytest.approx(-mu["cuello_der"][0])


def test_parpadeo_disparado_por_cambio_de_mirada():
    from inmoov_borde.animacion.capas import Parpadeo

    p = Parpadeo(semilla=1, t0=100.0)  # el espontáneo no llega antes de t=100
    p.muestra(5.0)
    assert p.disparar(5.0) is True
    p.muestra(5.02)
    assert p.inicios == [5.02]
    assert p.disparar(5.05) is False  # ya está parpadeando
    assert p._proximo > 5.02 + 0.3  # el siguiente se sortea desde aquí
