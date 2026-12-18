"""Pruebas de limpieza.py. Sin Pipecat: `uv run --no-project --with pytest pytest -q test_limpieza.py` (en esta carpeta).

Los casos de eco son los que dijo qwen3:1.7b en el simulador el 18 dic.
"""

import pytest
from limpieza import es_eco, primera_frase, sin_simbolos


@pytest.mark.parametrize(
    ("frase", "persona"),
    [
        ("¿Qué hay en el laboratorio?", "¿Qué hay en el laboratorio?"),
        ("Pues papayar.", "Pues papayar."),
        ("Hola, ¿cómo?", "Hola, ¿cómo? Motería más."),
        ("To jest papayar.", "To jest papayar."),
        ("¿que hay en el LABORATORIO?", "¿Qué hay en el laboratorio?"),  # sin importar tildes ni mayúsculas
    ],
)
def test_eco(frase, persona):
    assert es_eco(frase, persona)


@pytest.mark.parametrize(
    ("frase", "persona"),
    [
        ("¡Hola!", "Hola"),  # una palabra: es un saludo de vuelta
        ("Me llamo InMoov.", "Me llamo Camilo."),
        ("Sí, puedo parpadear.", "¿Puedes parpadear?"),
        ("Hay un péndulo invertido.", "¿Qué hay en el laboratorio?"),
        ("En el laboratorio", "¿Qué hay en el gran laboratorio?"),  # las palabras están, pero no seguidas
        ("Hola, ¿cómo?", ""),
    ],
)
def test_no_eco(frase, persona):
    assert not es_eco(frase, persona)


def test_quita_emojis_y_markdown():
    assert sin_simbolos("¿Qué hay en el laboratorio? 🧪🔧") == "¿Qué hay en el laboratorio? "
    assert sin_simbolos("**Hola**, soy InMoov ❤️👍🏽") == "Hola, soy InMoov "
    assert sin_simbolos("👨‍🔬 listo ⭐") == " listo "


def test_deja_el_espanol_intacto():
    texto = "¡Sí! Mañana a las 3, «péndulo» – 45° y 2,5 m… ¿vale?"
    assert sin_simbolos(texto) == texto


def test_primera_frase_mientras_escribe():
    assert primera_frase("Hola, ¿cómo") is None
    assert primera_frase("Hola, ¿cómo?") is None  # falta el espacio: puede venir «?!» o «...»
    assert primera_frase("Hola, ¿cómo? Me") == ("Hola, ¿cómo?", "Me")
    assert primera_frase("Sí... claro. Y") == ("Sí...", "claro. Y")


def test_primera_frase_al_terminar():
    assert primera_frase("Me llamo InMoov", final=True) == ("Me llamo InMoov", "")
    assert primera_frase("  Me llamo InMoov.  ", final=True) == ("Me llamo InMoov.", "")
