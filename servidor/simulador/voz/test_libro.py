"""Pruebas del libro de respuestas, su publicación y el registro. Sin Pipecat ni modelos, en segundos:

uv run --no-project --with pytest --with pyyaml pytest -q test_libro.py test_limpieza.py   (en esta carpeta)
"""

import shutil
import sqlite3
from pathlib import Path

import examen
import publicar_libro as pub
import pytest
import registro
from libro import NO_SE_OYO, Charla, FichaInvalida, Libro

RAIZ = Path(__file__).resolve().parents[3]
CONTENIDO, EVALUACION = RAIZ / "contenido", RAIZ / "evaluacion"


@pytest.fixture(scope="module")
def libro():
    return Libro.leer(CONTENIDO)


@pytest.fixture
def contenido(tmp_path):
    return Path(shutil.copytree(CONTENIDO, tmp_path / "contenido"))


def grabar_falso(texto, destino):
    destino.write_bytes(texto.encode())


# ---- el examen
def test_examen(libro):
    r = examen.correr(libro, EVALUACION)
    print(r.resumen())
    assert r.fallas["limite"] == []  # RNF-14: ni una
    assert r.fallas["casi"] == []  # ni un invento
    assert r.fallas["valida"] == []
    assert r.fallas["charlas"] == []
    assert len(r.fallas["ficha"]) <= 0.1 * r.total["ficha"], r.fallas["ficha"]


def test_el_examen_no_copia_las_fichas(libro):
    """Una pregunta copiada de una ficha siempre acierta: no mide nada."""
    import yaml
    from libro import normalizar

    casos = yaml.safe_load((EVALUACION / "casos.yaml").read_text(encoding="utf-8"))
    en_fichas = {normalizar(p) for f in libro.fichas.values() for p in f.preguntas}
    assert [c for c, _ in casos["ficha"] if normalizar(c) in en_fichas] == []


def test_ninguna_respuesta_dice_que_controla_otra_cosa(libro):
    for d in (libro.decidir(p, Charla()) for p in ("¿Controlas el péndulo?", "Apaga la luz")):
        assert d.tipo == "limite" and "no lo controlo" in d.oraciones[0]


def test_frases_recolectadas(libro, tmp_path):
    carpeta = tmp_path / "recolectadas"
    carpeta.mkdir()
    (carpeta / "control-a.txt").write_text("# comentario\nMueve el péndulo\n\n¿Qué es el péndulo?\n")
    (carpeta / "preguntas-patio.txt").write_text("¿Qué es el péndulo?\n")
    informe = examen.recolectadas(libro, tmp_path)
    assert "control-a.txt: 1 de 2 como corresponde" in informe and "preguntas-patio.txt: 1 de 1 con ficha" in informe
    assert "Mueve el péndulo" not in informe  # lo que salió bien no hace ruido
    (carpeta / "otra.txt").write_text("hola")
    with pytest.raises(ValueError, match="otra.txt"):
        examen.recolectadas(libro, tmp_path)


def test_las_frases_del_repo_se_pueden_leer(libro):
    assert examen.recolectadas(libro, EVALUACION)


@pytest.mark.parametrize(("oido", "tipo"), [("Olha.", "ficha"), ("Apara la luz.", "limite")])
def test_lo_que_el_oido_confunde(libro, oido, tipo):
    assert libro.decidir(oido, Charla()).tipo == tipo


# ---- la charla
def test_sin_modelo_nunca_lo_pide(libro):
    assert libro.decidir("¿Quién ganó el mundial?", Charla()).tipo == "no_se"
    assert libro.decidir("¿Quién ganó el mundial?", Charla(), modelo=True).tipo == "modelo"


def test_lo_del_laboratorio_no_llega_al_modelo(libro):
    assert libro.decidir("¿Cuánto cuesta el péndulo?", Charla(), modelo=True).tipo == "no_se"


def test_no_entender_no_borra_el_hilo(libro):
    charla = Charla()
    libro.decidir("¿Qué es el péndulo?", charla)
    assert libro.decidir(NO_SE_OYO, charla).tipo == "repetir"
    assert libro.decidir("sí", charla).tipo == "mas"


def test_todo_lo_que_dice_esta_en_la_lista_por_grabar(libro):
    por_grabar = set(libro.oraciones())
    for frase in (
        "Hola",
        "¿Qué es el péndulo?",
        "¿cómo funciona?",
        "apaga la luz",
        "asdf",
        "",
        "¿cuántos proyectos hay?",
    ):
        assert set(libro.decidir(frase, Charla()).oraciones) <= por_grabar


# ---- publicar
def test_publica_cambia_y_vuelve(contenido, tmp_path):
    libros = tmp_path / "libros"
    v1, _ = pub.publicar(contenido, EVALUACION, libros, grabar_falso)
    p = pub.leer_publicado(libros)
    assert p.libro.version == v1
    assert all((p.audio / f"{pub.clave_audio(o, p.voz)}.wav").exists() for o in p.libro.oraciones())
    assert pub.publicar(contenido, EVALUACION, libros, grabar_falso)[0] == v1  # sin cambios, la misma versión

    ficha = contenido / "fichas/pendulo/que-es.yaml"
    ficha.write_text(ficha.read_text().replace("Es un brazo con una hélice en la punta.", "Es un brazo con hélice."))
    grabadas = []
    v2, _ = pub.publicar(contenido, EVALUACION, libros, lambda t, d: (grabadas.append(t), grabar_falso(t, d)))
    assert v2 != v1 and grabadas == ["Es un brazo con hélice."]  # solo se graba lo nuevo
    assert pub.leer_publicado(libros).libro.version == v2
    assert pub.volver(libros) == v1
    assert pub.leer_publicado(libros).libro.version == v1


def test_no_publica_un_libro_que_inventa(contenido, tmp_path):
    libros = tmp_path / "libros"
    v1, _ = pub.publicar(contenido, EVALUACION, libros, grabar_falso)
    ficha = contenido / "fichas/pendulo/que-es.yaml"
    ficha.write_text(ficha.read_text().replace("preguntas:\n", "preguntas:\n  - ¿Cuánto cuesta el péndulo?\n"))
    with pytest.raises(pub.NoSePublica, match="cuesta"):
        pub.publicar(contenido, EVALUACION, libros, grabar_falso)
    assert pub.leer_publicado(libros).libro.version == v1


def test_en_feria_no_salen_maquetas(contenido, tmp_path):
    libros = tmp_path / "libros"
    pub.publicar(contenido, EVALUACION, libros, grabar_falso)
    assert pub.leer_publicado(libros, maquetas=False) is None
    with pytest.raises(pub.NoSePublica):
        pub.publicar(contenido, EVALUACION, tmp_path / "otros", grabar_falso, maquetas=False)


def test_libro_roto_usa_el_anterior(contenido, tmp_path):
    libros = tmp_path / "libros"
    v1, _ = pub.publicar(contenido, EVALUACION, libros, grabar_falso)
    ficha = contenido / "fichas/pendulo/que-es.yaml"
    ficha.write_text(ficha.read_text().replace("en la punta.", "en la punta!"))
    v2, _ = pub.publicar(contenido, EVALUACION, libros, grabar_falso)
    (libros / v2 / "libro.json").write_text("{")
    assert pub.leer_publicado(libros).libro.version == v1


@pytest.mark.parametrize(
    ("cambio", "mensaje"),
    [
        (("estado: maqueta", "estado: revisada"), "revisada_por"),
        (("id: pendulo-que-es", "id: otro"), "el id tiene que ser «pendulo-que-es»"),
        (("fuente: https://github.com/railab-usach/pendulo-pid", "fuente:"), "falta la fuente"),
        (("en la punta.", "en la punta"), "termina en punto"),
        (("en la punta.", "en la punta " + "y sigue " * 30 + "."), "el tope es 40"),
        (("respuesta:", "repuesta:"), "campos que no existen: repuesta"),
    ],
)
def test_una_ficha_mala_explica_que_arreglar(contenido, cambio, mensaje):
    ficha = contenido / "fichas/pendulo/que-es.yaml"
    ficha.write_text(ficha.read_text().replace(*cambio))
    with pytest.raises(FichaInvalida, match=mensaje) as e:
        Libro.leer(contenido)
    assert "pendulo/que-es.yaml" in str(e.value)


# ---- registro
def test_registro_sin_texto(tmp_path):
    ruta = tmp_path / "r" / "turnos.db"
    registro.guardar(registro.Turno(sesion="a", turno=1, ruta="ficha", ficha_1="pendulo-que-es", ms_total=2100), ruta)
    registro.guardar(registro.Turno(sesion="a", turno=2, ruta="no_se", ms_total=1900), ruta)
    columnas = {c[1] for c in sqlite3.connect(ruta).execute("PRAGMA table_info(turnos)")}
    assert not columnas & {"texto", "texto_persona", "texto_robot", "audio"}
    assert "2 turnos" in registro.resumen(ruta) and "ficha: 1 · mediana 2.1 s" in registro.resumen(ruta)
