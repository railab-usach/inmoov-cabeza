"""Limpieza de la respuesta del LLM antes de que el robot la diga (funciones puras, sin Pipecat, para probarlas solas).

qwen3:1.7b en la CPU a veces parte repitiendo lo que dijo la persona («¿Qué hay en el laboratorio?» → «¿Qué hay en el
laboratorio? 🧪🔧») o pone emojis, aunque el prompt lo prohíba (visto el 18 dic en el simulador). Estas funciones lo
corrigen de forma fija; las usa `LimpiarRespuesta` en bot.py.
"""

from __future__ import annotations

import re
import unicodedata

# Lo que el robot dice si al limpiar no queda nada (la respuesta era solo un eco o solo emojis).
RESPALDO = "Perdona, no sé qué responder a eso."
MIN_PALABRAS_ECO = 2  # un «¡Hola!» de vuelta a un «Hola» es un saludo, no un eco

# Emojis y pictogramas (con sus uniones: ZWJ y selector de variante) y los símbolos de Markdown que Piper leería en voz
# alta. No toca letras, números ni la puntuación del español (¿ ¡ « » … –).
_SIMBOLOS = re.compile("[\U0001f000-\U0001faff⌀-⏿☀-➿⬀-⯿️‍*#]")
_FIN_FRASE = re.compile(r"[.!?…]+\s+")
_PALABRA = re.compile(r"\w+")


def sin_simbolos(texto: str) -> str:
    """Quita emojis, asteriscos y almohadillas."""
    return _SIMBOLOS.sub("", texto)


def primera_frase(texto: str, final: bool = False) -> tuple[str, str] | None:
    """Separa la primera oración del resto.

    Mientras el LLM escribe, la oración está completa recién cuando a su punto le sigue un espacio; si todavía no,
    devuelve None. Con `final=True` (terminó la respuesta), todo lo que hay es la primera oración.
    """
    m = _FIN_FRASE.search(texto)
    if m:
        return texto[: m.end()].strip(), texto[m.end() :]
    if final:
        return texto.strip(), ""
    return None


def _palabras(texto: str) -> list[str]:
    """Palabras en minúscula y sin tildes, para comparar sin que importen la puntuación ni los acentos."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return _PALABRA.findall(sin_tildes)


def es_eco(frase: str, persona: str) -> bool:
    """True si la frase repite seguido, palabra por palabra, algo que dijo la persona (al menos dos palabras)."""
    f, p = _palabras(frase), _palabras(persona)
    if len(f) < MIN_PALABRAS_ECO:
        return False
    return any(p[i : i + len(f)] == f for i in range(len(p) - len(f) + 1))
