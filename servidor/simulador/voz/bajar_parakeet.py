"""Baja Parakeet TDT 0.6B v3 int8 para sherpa-onnx (NVIDIA, CC-BY-4.0) a /modelos/parakeet. Solo biblioteca estándar."""

import tarfile
import urllib.request
from pathlib import Path

URL = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
    "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2"
)
DESTINO = Path("/modelos/parakeet")

if __name__ == "__main__":
    DESTINO.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(URL, timeout=600) as r, tarfile.open(fileobj=r, mode="r|bz2") as tar:
        tar.extractall(DESTINO, filter="data")
    encoder = DESTINO / "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8" / "encoder.int8.onnx"
    assert encoder.stat().st_size > 600_000_000, "El modelo bajó incompleto"
    print("Parakeet listo en", encoder.parent)
