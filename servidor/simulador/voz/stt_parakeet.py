"""Voz a texto con Parakeet TDT 0.6B v3 (NVIDIA, CC-BY-4.0) por sherpa-onnx, en CPU.

Medido el 18 dic en el Xeon del lab, con 24 frases de 3 voces sintéticas: 11,1 % de palabras mal reconocidas y
~0,7 s por frase, contra 31,9 % de Moonshine small-es y 19,4 % de Whisper small (que tardó 6,6 s por frase sin AVX2).
Pipecat 1.19 no trae este servicio: se arma igual que el de Moonshine, sobre los tramos que corta el VAD.
"""

from __future__ import annotations

import asyncio
import functools
import unicodedata
from collections.abc import AsyncGenerator
from pathlib import Path

import numpy as np
import sherpa_onnx
from libro import NO_SE_OYO
from loguru import logger
from pipecat.frames.frames import Frame, TranscriptionFrame
from pipecat.services.settings import STTSettings
from pipecat.services.stt_service import SegmentedSTTService
from pipecat.transcriptions.language import Language
from pipecat.utils.time import time_now_iso8601

HZ = 16000
HILOS = 4


def es_latino(texto: str) -> bool:
    """Parakeet v3 adivina el idioma entre 25; a veces cae en ruso. Solo se aceptan letras latinas."""
    return all(not c.isalpha() or unicodedata.name(c, "").startswith("LATIN") for c in texto)


@functools.cache
def cargar(carpeta: Path) -> sherpa_onnx.OfflineRecognizer:
    """Se carga una sola vez (640 MB, ~2,4 s) y la comparten todas las conversaciones.

    Un solo argumento, a propósito: para functools.cache, `cargar(c)` y `cargar(c, 4)` son llamadas distintas. Con los
    hilos como segundo argumento se cargaba otra copia en la primera conversación, y se perdía la primera frase.
    """
    return sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=str(carpeta / "encoder.int8.onnx"),
        decoder=str(carpeta / "decoder.int8.onnx"),
        joiner=str(carpeta / "joiner.int8.onnx"),
        tokens=str(carpeta / "tokens.txt"),
        num_threads=HILOS,
        model_type="nemo_transducer",
    )


class ParakeetSTTService(SegmentedSTTService):
    @property
    def wants_wav_segments(self) -> bool:
        return False  # PCM de 16 bits tal cual

    @property
    def segment_sample_rate(self) -> int:
        return HZ

    def __init__(self, *, carpeta: Path, **kwargs) -> None:
        # SegmentedSTTService marca como final el texto de cada tramo, así que el turno se cierra apenas llega; este
        # tiempo es solo la red de seguridad si no llega. Medido el 18 dic en el simulador: el texto llega 1,5–1,7 s
        # después de que la persona calla (0,3 s del VAD más 1,2–1,4 s de Parakeet).
        kwargs.setdefault("ttfs_p99_latency", 2.0)
        kwargs.setdefault("settings", STTSettings(model="parakeet-tdt-0.6b-v3-int8", language="es"))
        super().__init__(**kwargs)
        self._rec = cargar(carpeta)

    def can_generate_metrics(self) -> bool:
        return True

    def _transcribir(self, x: np.ndarray) -> str:
        s = self._rec.create_stream()
        s.accept_waveform(HZ, x)
        self._rec.decode_stream(s)
        return s.result.text.strip()

    async def run_stt(self, audio: bytes) -> AsyncGenerator[Frame | None, None]:
        await self.start_processing_metrics()
        x = np.frombuffer(audio, dtype=np.int16).astype(np.float32) / 32768.0
        texto = await asyncio.to_thread(self._transcribir, x)
        await self.stop_processing_metrics()
        if not texto:
            return
        if not es_latino(texto):
            logger.warning("Transcripción descartada: no viene en letras latinas")
            logger.debug(f"Transcripción descartada: [{texto}]")
            texto = NO_SE_OYO  # el robot pide que repitan, en vez de quedarse callado
        logger.debug(f"Transcripción: [{texto}]")
        yield TranscriptionFrame(texto, self._user_id, time_now_iso8601(), Language.ES)
