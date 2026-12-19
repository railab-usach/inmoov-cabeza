# Servicio de voz del simulador (ADR-0013): Pipecat con STT, LLM y TTS en la CPU del servidor (sin GPU).
# Lo levanta servidor/simulador/compose.yaml.
FROM python:3.12-slim
RUN pip install --no-cache-dir "pipecat-ai[websocket,piper,moonshine,ollama,silero]==1.19.0" uvicorn==0.58.0 paho-mqtt==2.2.0 pyyaml==6.0.4 \
    sherpa-onnx==2.0.4
ENV MODELOS_DIR=/modelos
# Los modelos se bajan al construir la imagen, no en la primera conversación:
# - voz de Piper es_ES-davefx-medium: datos CC0 (ficha del modelo). El motor piper-tts 1.9.2 es GPL-3.0-or-later:
#   va en esta imagen, que no se distribuye; si algún día se distribuye, se cambia por sherpa-onnx (ADR-0013).
# - Parakeet TDT 0.6B v3 int8 (NVIDIA, CC-BY-4.0) para sherpa-onnx: la voz a texto por defecto (642 MB).
# - Moonshine small-streaming en español, solo si STT_MOTOR=moonshine: el código es MIT, pero los modelos que no son
#   en inglés van con la «Moonshine AI Community License» (15 jun 2025): gratis para investigación (ADR-0013).
RUN python -c "from pathlib import Path; from piper_tts.download_voices import download_voice; p = Path('/modelos/piper'); p.mkdir(parents=True, exist_ok=True); download_voice('es_ES-davefx-medium', p)" \
 && python -c "from moonshine_voice import get_model_for_language, string_to_model_arch; print(get_model_for_language('es', string_to_model_arch('small-streaming')))"
WORKDIR /app
COPY bajar_parakeet.py ./
RUN python bajar_parakeet.py
COPY bot.py responder.py libro.py publicar_libro.py examen.py registro.py stt_parakeet.py limpieza.py sistema.md ./
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('VOZ_PUERTO', '8093') + '/salud', timeout=2)"
# Sin ningún libro publicado (la primera vez), publica el que hay en contenido/. Si falla, la voz parte igual y lo avisa.
CMD ["sh", "-c", "[ -e /libros/actual ] || python publicar_libro.py; exec python -u bot.py"]
