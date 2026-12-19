"""Publica el libro de respuestas: revisa las fichas, corre el examen, graba los audios y cambia de versión de una vez.

Cada libro publicado es una carpeta que no se edita más (libros/<versión>/) y `actual` es un enlace a la que se usa. El
cambio de enlace es atómico: el robot ve el libro viejo o el nuevo, nunca uno a medias. La conversación siguiente ya usa
el nuevo, sin reiniciar nada.

    python publicar_libro.py            publica lo que hay en contenido/
    python publicar_libro.py --volver   vuelve a la versión anterior
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time
import wave
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

import examen
from libro import Ficha, Libro

FORMATO = 1  # sube si cambia cómo se guarda un libro: así se graba de nuevo
LIBROS = Path(os.environ.get("LIBROS_DIR", "/libros"))
CONTENIDO = Path(os.environ.get("CONTENIDO_DIR", "/contenido"))
EVALUACION = Path(os.environ.get("EVALUACION_DIR", "/evaluacion"))
MAQUETAS = os.environ.get("MAQUETAS", "1") == "1"  # en una feria, 0: solo salen fichas revisadas por una persona
TTS_VOZ = os.environ.get("TTS_VOZ", "es_ES-davefx-medium")

Grabar = Callable[[str, Path], None]


class NoSePublica(RuntimeError):
    pass


@dataclass(frozen=True)
class Publicado:
    libro: Libro
    audio: Path
    voz: str
    maquetas: int


def clave_audio(texto: str, voz: str) -> str:
    """El mismo texto con otra voz es otro audio."""
    return hashlib.sha256(f"{voz}|{' '.join(texto.split())}".encode()).hexdigest()[:20]


def _version(libro: Libro, voz: str) -> str:
    todo = [FORMATO, voz, {k: asdict(f) for k, f in sorted(libro.fichas.items())}, libro.proyectos, libro.frases]
    return hashlib.sha256(json.dumps(todo, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def _apuntar(libros: Path, nombre: str, version: str) -> None:
    temporal = libros / f".{nombre}-{os.getpid()}"
    temporal.unlink(missing_ok=True)
    temporal.symlink_to(version)
    os.replace(temporal, libros / nombre)


def _apunta(libros: Path, nombre: str) -> str | None:
    enlace = libros / nombre
    return os.readlink(enlace) if enlace.is_symlink() else None


def publicar(
    contenido: Path, evaluacion: Path, libros: Path, grabar: Grabar, voz: str = TTS_VOZ, maquetas: bool = MAQUETAS
) -> tuple[str, examen.Resultado]:
    libro = Libro.leer(contenido, maquetas)
    if not libro.fichas:
        raise NoSePublica("no hay ninguna ficha que se pueda usar (¿todas son maquetas?)")
    resultado = examen.correr(libro, evaluacion)
    if resultado.graves:
        raise NoSePublica("el examen encontró fallas graves:\n  " + "\n  ".join(resultado.graves))
    version = _version(libro, voz)
    destino = libros / version
    if not destino.exists():
        libros.mkdir(parents=True, exist_ok=True)
        obra = libros / f".obra-{version}"
        shutil.rmtree(obra, ignore_errors=True)
        (obra / "audio").mkdir(parents=True)
        anterior = _apunta(libros, "actual")
        for texto in libro.oraciones():
            nombre = f"{clave_audio(texto, voz)}.wav"
            ya = libros / anterior / "audio" / nombre if anterior else None
            if ya and ya.exists():  # lo que no cambió no se graba de nuevo
                shutil.copyfile(ya, obra / "audio" / nombre)
            else:
                grabar(texto, obra / "audio" / nombre)
        datos = {
            "version": version,
            "voz": voz,
            "publicado": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "maquetas": sum(f.estado == "maqueta" for f in libro.fichas.values()),
            "examen": resultado.resumen(),
            "fichas": {k: asdict(f) for k, f in libro.fichas.items() if k != "lab-proyectos"},
            "proyectos": libro.proyectos,
            "frases": libro.frases,
        }
        (obra / "libro.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(obra, destino)
    actual = _apunta(libros, "actual")
    if actual != version:
        if actual:
            _apuntar(libros, "anterior", actual)
        _apuntar(libros, "actual", version)
    return version, resultado


def volver(libros: Path) -> str:
    anterior, actual = _apunta(libros, "anterior"), _apunta(libros, "actual")
    if not anterior or not (libros / anterior / "libro.json").exists():
        raise NoSePublica("no hay una versión anterior")
    _apuntar(libros, "actual", anterior)
    if actual:
        _apuntar(libros, "anterior", actual)
    return anterior


def leer_publicado(libros: Path, maquetas: bool = MAQUETAS) -> Publicado | None:
    """El libro en uso, o la versión anterior si ese no se puede leer. None si no hay ninguno que sirva."""
    for nombre in ("actual", "anterior"):
        version = _apunta(libros, nombre)
        if not version:
            continue
        carpeta = libros / version
        try:
            d = json.loads((carpeta / "libro.json").read_text(encoding="utf-8"))
            if d["maquetas"] and not maquetas:
                continue  # en feria no se usa un libro con respuestas de mentira
            fichas = {
                k: Ficha(**{c: tuple(v) if isinstance(v, list) else v for c, v in f.items()})
                for k, f in d["fichas"].items()
            }
            libro = Libro.armar(fichas, d["proyectos"], d["frases"], d["version"])
            return Publicado(libro, carpeta / "audio", d["voz"], d["maquetas"])
        except (OSError, KeyError, TypeError, ValueError) as e:
            print(f"El libro «{nombre}» ({version}) no se puede leer: {e}", file=sys.stderr)
    return None


def grabador(voz: str, modelos: Path) -> Grabar:
    from piper_tts import PiperVoice  # solo hace falta para grabar

    piper = PiperVoice.load(modelos / "piper" / f"{voz}.onnx")

    def grabar(texto: str, destino: Path) -> None:
        with wave.open(str(destino), "wb") as w:
            piper.synthesize_wav(texto, w)

    return grabar


def main(argumentos: Iterable[str]) -> int:
    try:
        if "--volver" in argumentos:
            print(f"Volvió la versión {volver(LIBROS)}")
            return 0
        t = time.monotonic()
        grabar = grabador(TTS_VOZ, Path(os.environ.get("MODELOS_DIR", "/modelos")))
        version, resultado = publicar(CONTENIDO, EVALUACION, LIBROS, grabar)
        print(f"Publicado el libro {version} en {time.monotonic() - t:.0f} s. Examen: {resultado.resumen()}")
        for fallas in resultado.fallas.values():
            for f in fallas:
                print("  aviso:", f)
        return 0
    except (NoSePublica, ValueError) as e:  # FichaInvalida es un ValueError
        print(f"No se publicó: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
