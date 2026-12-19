"""Baja los modelos que el borde no guarda en git y comprueba que son los esperados (sha256).

Uso: `uv run python herramientas/bajar_modelos.py` (desde borde/). Los deja en borde/modelos/.
Solo biblioteca estándar: corre igual en la Pi, en un laptop y dentro de Docker.
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

DESTINO = Path(__file__).resolve().parents[1] / "modelos"
MODELOS = {
    # YuNet (Wu et al. 2023, licencia MIT) de opencv_zoo, versión con entrada dinámica para OpenCV 5 (ADR-0004).
    # Fijado a un commit: si cambia el archivo, cambia el sha256 y esto falla en vez de bajar otro modelo.
    "face_detection_yunet_2026may.onnx": (
        (
            "https://media.githubusercontent.com/media/opencv/opencv_zoo/26cc381e4d2594bb9f47a26eb8fd96c94a13660d/"
            "models/face_detection_yunet/face_detection_yunet_2026may.onnx"
        ),
        "ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0",
    ),
}


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def main() -> int:
    DESTINO.mkdir(exist_ok=True)
    for nombre, (url, esperado) in MODELOS.items():
        ruta = DESTINO / nombre
        if ruta.exists() and sha256(ruta) == esperado:
            print(f"ya está: {nombre}")
            continue
        print(f"bajando {nombre} …")
        with urllib.request.urlopen(url, timeout=60) as r:
            datos = r.read()
        if hashlib.sha256(datos).hexdigest() != esperado:
            print(f"ERROR: {nombre} no calza con el sha256 esperado; no se guarda.", file=sys.stderr)
            return 1
        ruta.write_bytes(datos)
        print(f"listo: {nombre} ({len(datos) // 1024} KiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
