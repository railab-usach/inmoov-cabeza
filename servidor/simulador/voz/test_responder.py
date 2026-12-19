"""El libro dentro de la tubería de Pipecat, con una voz falsa que demora lo mismo que una real (sin modelos):

uv run --no-project --with pytest --with pyyaml --with "pipecat-ai[piper]==1.19.0" pytest -q test_responder.py
"""

import ast
import asyncio
import wave
from pathlib import Path

import pipecat.services.piper.tts as piper_tts
import pytest
from libro import NO_SE_OYO, Decision, Libro
from limpieza import RESPALDO, es_eco, primera_frase, sin_simbolos
from loguru import logger
from pipecat.frames.frames import (
    AggregatedTextFrame,
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    InterruptionFrame,
    LLMContextFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
    OutputAudioRawFrame,
    TTSAudioRawFrame,
    TTSTextFrame,
)
from pipecat.observers.base_observer import BaseObserver
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.services.piper.tts import PiperTTSSettings
from pipecat.services.tts_service import TTSService
from pipecat.transports.base_output import BaseOutputTransport
from pipecat.transports.base_transport import TransportParams
from pipecat.workers.runner import WorkerRunner
from publicar_libro import clave_audio
from responder import LibroDeRespuestas, PiperConGrabaciones

HZ = 16000
AQUI = Path(__file__).parent
LIBRO = Libro.leer(AQUI.parents[2] / "contenido")
FICHA = LIBRO.fichas["pendulo-que-es"]


def _limpiar_respuesta():
    """La clase real de bot.py, sin importar bot.py (que carga los modelos de voz)."""
    fuente = (AQUI / "bot.py").read_text(encoding="utf-8")
    clase = next(n for n in ast.parse(fuente).body if isinstance(n, ast.ClassDef) and n.name == "LimpiarRespuesta")
    espacio = {**globals(), "logger": logger, "RESPALDO": RESPALDO}
    exec(
        "from __future__ import annotations\nfrom pipecat.frames.frames import Frame\n"
        "from pipecat.processors.frame_processor import FrameDirection\n" + ast.get_source_segment(fuente, clase),
        espacio,
    )
    return espacio["LimpiarRespuesta"]


_USADOS = (es_eco, primera_frase, sin_simbolos, LLMFullResponseEndFrame, LLMFullResponseStartFrame, AggregatedTextFrame)


class FalsoLLM(FrameProcessor):
    def __init__(self):
        super().__init__()
        self.recibido = []

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame):
            self.recibido.append(frame.context.get_messages())
            await self.push_frame(LLMFullResponseStartFrame())
            await self.push_frame(LLMTextFrame("No sé mucho de fútbol."))
            await self.push_frame(LLMFullResponseEndFrame())
            return
        await self.push_frame(frame, direction)


class VozFalsa(TTSService):
    def __init__(self):
        super().__init__(push_start_frame=True, push_stop_frames=True, sample_rate=HZ)
        self.dicho = []

    async def run_tts(self, text, context_id):
        self.dicho.append(text)
        for _ in range(5):  # medio segundo por oración
            yield TTSAudioRawFrame(b"\0\0" * (HZ // 10), HZ, 1, context_id=context_id)


class Parlante(BaseOutputTransport):
    async def start(self, frame):
        await super().start(frame)
        await self.set_transport_ready(frame)

    async def write_frame(self, frame, *_):
        if isinstance(frame, OutputAudioRawFrame):
            await asyncio.sleep(len(frame.audio) / 2 / HZ)
        return True


async def _turno(mensajes, modelo=False, cortar=None):
    decisiones, del_parlante = [], []

    async def al_decidir(d: Decision, texto, ms):
        decisiones.append(d)

    async def disponible():
        return modelo

    contexto = LLMContext()
    for m in mensajes:
        contexto.add_message(m)
    antes = len(mensajes)
    voz, llm, empezo, termino = VozFalsa(), FalsoLLM(), asyncio.Event(), asyncio.Event()

    class Mira(BaseObserver):
        async def on_push_frame(self, data):
            if isinstance(data.frame, BotStartedSpeakingFrame):
                empezo.set()
            elif isinstance(data.frame, BotStoppedSpeakingFrame):
                termino.set()
            elif isinstance(data.frame, TTSTextFrame) and isinstance(data.source, BaseOutputTransport):
                del_parlante.append(data.frame.text)

    tarea = PipelineWorker(
        Pipeline(
            [
                LibroDeRespuestas(LIBRO, al_decidir, disponible),
                llm,
                _limpiar_respuesta()(contexto),
                voz,
                Parlante(TransportParams(audio_out_enabled=True, audio_out_sample_rate=HZ)),
                LLMContextAggregatorPair(contexto).assistant(),
            ]
        ),
        params=PipelineParams(audio_out_sample_rate=HZ),
        observers=[Mira()],
        enable_rtvi=False,
    )
    corredor = WorkerRunner(handle_sigint=False)
    await corredor.add_workers(tarea)
    corriendo = asyncio.create_task(corredor.run())
    await tarea.queue_frames([LLMContextFrame(context=contexto)])
    await asyncio.wait_for(empezo.wait(), 10)
    if cortar:
        await asyncio.sleep(cortar)
        await tarea.queue_frames([InterruptionFrame()])
    await asyncio.wait_for(termino.wait(), 10)
    await asyncio.sleep(0.2)
    await tarea.cancel()
    await asyncio.wait_for(corriendo, 10)
    historial = [m["content"] for m in contexto.get_messages()[antes:] if m["role"] == "assistant"]
    return decisiones, voz.dicho, historial, llm.recibido, list(dict.fromkeys(del_parlante))


def _persona(texto):
    return {"role": "user", "content": texto}


def turno(*a, **k):
    return asyncio.run(_turno(*a, **k))


def test_dice_la_ficha_completa_y_nada_mas():
    decisiones, dicho, historial, al_llm, _ = turno([_persona("¿Qué es el péndulo?")], modelo=True)
    assert decisiones[0].ficha == "pendulo-que-es"
    assert dicho == [*FICHA.respuesta, *LIBRO.frases["oferta"]]  # sin «no sé qué responder» al final
    assert historial == [" ".join(dicho)]
    assert al_llm == []


def test_si_lo_cortan_recuerda_solo_lo_que_termino():
    _, _, historial, _, del_parlante = turno([_persona("¿Qué es el péndulo?")], cortar=0.75)
    assert historial == [FICHA.respuesta[0]]
    assert del_parlante == [FICHA.respuesta[0]]  # lo que muestra la página sale de aquí


def test_un_ruido_pide_que_repitan():
    charla = [
        _persona("¿Qué es el péndulo?"),
        {"role": "assistant", "content": "Es"},
        {"role": "developer", "content": NO_SE_OYO},
    ]
    decisiones, dicho, _, al_llm, _ = turno(charla, modelo=True)
    assert decisiones[0].tipo == "repetir" and dicho == LIBRO.frases["repetir"] and al_llm == []


def test_el_modelo_recibe_solo_lo_ultimo():
    larga = [
        m for i in range(10) for m in (_persona(f"pregunta {i}"), {"role": "assistant", "content": f"respuesta {i}"})
    ]
    decisiones, dicho, _, al_llm, _ = turno([*larga, _persona("¿Quién ganó el mundial?")], modelo=True)
    assert decisiones[0].tipo == "modelo" and dicho == ["No sé mucho de fútbol."]
    assert len(al_llm[0]) == 3 and al_llm[0][-1]["content"] == "¿Quién ganó el mundial?"


def test_la_grabacion_suena_sin_calcularla(tmp_path, monkeypatch):
    class PiperQueNoDebeUsarse:
        class config:
            sample_rate = 22050

        def synthesize(self, *_a, **_k):
            raise AssertionError("esta oración ya estaba grabada")

    (tmp_path / "voz.onnx").touch()
    monkeypatch.setattr(piper_tts.PiperVoice, "load", lambda *_a, **_k: PiperQueNoDebeUsarse())
    with wave.open(str(tmp_path / f"{clave_audio('¡Hola!', 'voz')}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"\1\0" * 100)
    voz = PiperConGrabaciones(
        grabaciones=tmp_path, voz="voz", download_dir=tmp_path, settings=PiperTTSSettings(voice="voz")
    )

    async def juntar():
        return [f async for f in voz.run_tts(" ¡Hola! ", "c1")]

    (frame,) = asyncio.run(juntar())
    assert frame.audio == b"\1\0" * 100 and frame.sample_rate == 22050 and frame.context_id == "c1"


if __name__ == "__main__":
    pytest.main(["-q", __file__])
