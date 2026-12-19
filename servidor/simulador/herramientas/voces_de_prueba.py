"""Graba tres preguntas de prueba con una voz de Piper distinta a la del robot, para medir turnos sin micrófono.

Corre dentro del contenedor de voz, que ya trae Piper; la voz es_MX-ald-medium se baja la primera vez (~60 MB, a
/tmp del contenedor). Deja /tmp/pregunta1.wav … pregunta3.wav dentro del contenedor; los pasos completos están en
medir_turnos.js. Con estas tres preguntas se midieron los turnos del 18 dic (docs/bitacora/2026-12-18-simulador.md).
"""

import wave
from pathlib import Path

from piper_tts import PiperVoice
from piper_tts.download_voices import download_voice

VOZ = "es_MX-ald-medium"
PREGUNTAS = ["Hola, ¿cómo te llamas?", "¿Qué hay en el laboratorio?", "¿Puedes parpadear?"]

carpeta = Path("/tmp/voces-de-prueba")
carpeta.mkdir(exist_ok=True)
download_voice(VOZ, carpeta)
voz = PiperVoice.load(carpeta / f"{VOZ}.onnx")
for i, texto in enumerate(PREGUNTAS, 1):
    with wave.open(f"/tmp/pregunta{i}.wav", "wb") as w:
        voz.synthesize_wav(texto, w)
    print(f"/tmp/pregunta{i}.wav: {texto}")
