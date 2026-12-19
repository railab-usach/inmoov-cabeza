"""Pruebas de la mirada (E2-2, RF-06) y de la elección de a quién mirar (RF-13), sin cámara ni red."""

import pytest

from inmoov_borde.animacion.mirada import Mirada, ParamMirada, a_frac, angulos_desde_imagen
from inmoov_borde.vision.detector import Cara
from inmoov_borde.vision.seguimiento import Seguidor

DT = 1 / 50


def correr(m: Mirada, segundos: float, t0: float = 0.0):
    serie = []
    for i in range(int(segundos / DT)):
        t = t0 + i * DT
        m.muestra(t)
        serie.append((t, list(m.cuello), list(m.ojos)))
    return serie


def test_ojos_primero_cuello_despues_sin_pasarse():
    m = Mirada()
    m.mirar(20.0, 0.0)
    serie = correr(m, 3.0)
    _, cuello, ojos = serie[int(0.1 / DT)]
    assert ojos[0] == pytest.approx(10.0)  # a los 0,1 s los ojos ya están en su tope hacia el objetivo
    assert cuello[0] < 5.0  # el cuello recién parte
    _, cuello_f, ojos_f = serie[-1]
    assert cuello_f[0] == pytest.approx(20.0, abs=0.5)  # el cuello llega
    assert abs(ojos_f[0]) < 0.5  # y los ojos vuelven al centro (contra-rotan)
    assert max(c[0] for _, c, _ in serie) <= 20.0 + 0.2  # RF-06.3: no se pasa de largo


def test_mirada_total_constante_mientras_el_cuello_llega():
    """Contra-rotación: cuello + ojos ≈ objetivo apenas los ojos alcanzan (como el reflejo vestíbulo-ocular)."""
    m = Mirada()
    m.mirar(8.0, 0.0)
    for _, cuello, ojos in correr(m, 2.0)[2:]:
        assert cuello[0] + ojos[0] == pytest.approx(8.0, abs=0.01)


def test_zona_muerta_solo_mueve_los_ojos():
    m = Mirada()
    m.mirar(3.0, -2.0)
    _, cuello, ojos = correr(m, 2.0)[-1]
    assert cuello == [0.0, 0.0]
    assert ojos == pytest.approx([3.0, -2.0])


def test_sin_objetivo_vuelve_al_frente():
    m = Mirada()
    m.mirar(30.0, 0.0)
    correr(m, 3.0)
    m.mirar(None)
    _, cuello, _ = correr(m, 15.0, t0=3.0)[-1]
    assert abs(cuello[0]) < 1.0


def test_signos_vistos_en_el_gemelo():
    """Cara a la izquierda de la imagen → a la izquierda del robot → fracciones positivas en ojos y giro."""
    az, el = angulos_desde_imagen(-0.5, 0.5)
    assert az > 0 and el > 0
    m = Mirada()
    m.mirar(az, el)
    correr(m, 3.0)
    mu = m.muestra(3.0)
    assert mu["cuello_giro"][0] > 0
    assert mu["cuello_adelante"][0] < 0  # mirar arriba = inclinar hacia atrás (+ es hacia delante en el gemelo)


def test_ojos_al_mismo_angulo_con_rangos_asimetricos():
    """En el gemelo el ojo izquierdo vertical va de -20° a +10° y el derecho de -15° a +15°: misma mirada, otra fracción."""
    m = Mirada()
    m.mirar(0.0, 3.0)  # dentro de la zona muerta: solo se mueven los ojos
    correr(m, 0.5)
    mu = m.muestra(0.5)
    assert mu["ojo_der_vertical"][0] == pytest.approx(3 / 15)
    assert mu["ojo_izq_vertical"][0] == pytest.approx(3 / 10)
    assert ParamMirada().alcance_ojos() == ((-10.0, 10.0), (-15.0, 10.0))
    assert a_frac(-25.0, (-50.0, 60.0)) == pytest.approx(-0.5)
    assert a_frac(90.0, (-50.0, 60.0)) == 1.0


def cara(x, dist):
    return Cara(x=x, y=0.0, ancho=0.2, dist_m=dist, conf=0.9)


def test_rf13_mira_a_la_mas_cercana_y_no_salta_antes_de_2_s():
    s = Seguidor()
    p = s.actualizar([cara(-0.5, 1.0), cara(0.5, 1.5)], t=0.0)
    assert p.cara.x == -0.5
    # la otra persona se acerca: no cambia antes de 2 s
    p = s.actualizar([cara(-0.5, 1.0), cara(0.5, 0.6)], t=1.0)
    assert p.cara.x == -0.5
    p = s.actualizar([cara(-0.5, 1.0), cara(0.5, 0.6)], t=2.1)
    assert p.cara.x == 0.5


def test_rf13_si_la_persona_se_va_cambia_altiro():
    s = Seguidor()
    s.actualizar([cara(-0.5, 1.0), cara(0.5, 1.5)], t=0.0)
    s.actualizar([cara(0.5, 1.5)], t=0.2)
    p = s.actualizar([cara(0.5, 1.5)], t=1.5)  # la primera ya pasó su tiempo de olvido
    assert p is not None and p.cara.x == 0.5


def test_parpado_sigue_al_ojo_hacia_abajo():
    from inmoov_borde.animacion.mirada import AcopleParpados

    a = AcopleParpados()
    abajo = a.muestra(0.0, {"ojo_der_vertical": -1.0, "ojo_izq_vertical": -1.0})
    # ojo der a -15°: párpado der a -0,9·15 = -13,5° de su rango (-20°) → -0,675
    assert abajo["parpado_der_sup"][0] == pytest.approx(-13.5 / 20)
    # ojo izq a -20° (su rango en el gemelo): -18° no cabe en el párpado izq (-15°) → se satura en -1
    assert abajo["parpado_izq_sup"][0] == -1.0
    arriba = a.muestra(0.0, {"ojo_der_vertical": 1.0, "ojo_izq_vertical": 1.0})
    assert arriba["parpado_der_sup"][0] == pytest.approx(0.5 * 15 / 15)  # sube la mitad
    assert a.muestra(0.0, None) == {}


def test_salto_grande_de_mirada_se_informa():
    m = Mirada()
    assert m.mirar(40.0, 0.0) == pytest.approx(40.0)  # desde el frente
    assert m.mirar(41.0, 0.0) == pytest.approx(1.0)  # la misma persona que se mueve un poco
    assert m.mirar(None) == 0.0
