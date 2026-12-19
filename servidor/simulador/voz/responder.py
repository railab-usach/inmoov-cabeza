"""Las dos piezas que conectan el libro de respuestas con Pipecat (docs/montaje.md): quién contesta y con qué audio."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable
from pathlib import Path

from libro import NO_SE_OYO, Charla, Decision, Libro
from loguru import logger
from pipecat.frames.frames import (
    AggregatedTextFrame,
    Frame,
    LLMContextFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
)
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.services.piper.tts import PiperTTSService
from publicar_libro import clave_audio


class LibroDeRespuestas(FrameProcessor):
    """Entre el historial y el modelo: si el libro sabe qué decir, lo dice y el modelo ni se entera.

    La respuesta sale con la misma forma que la del modelo (inicio, una oración por frame, fin): así la voz, las
    interrupciones y el historial funcionan igual. Si al robot lo cortan, en el historial queda solo lo que alcanzó a
    terminar.
    """

    def __init__(
        self,
        libro: Libro | None,
        al_decidir: Callable[[Decision, str, float], Awaitable[None]],
        modelo_disponible: Callable[[], Awaitable[bool]],
    ) -> None:
        super().__init__()
        self._libro = libro
        self._charla = Charla()
        self._al_decidir = al_decidir
        self._modelo_disponible = modelo_disponible

    @staticmethod
    def _persona(contexto: LLMContext) -> str:
        """Lo que dijo en este turno. Un ruido que cortó al robot llega como un mensaje que no es de la persona."""
        dicho: list[str] = []
        for m in reversed(contexto.get_messages()):
            if m.get("role") == "assistant":
                break
            if m.get("content") == NO_SE_OYO and not dicho:
                return NO_SE_OYO
            if m.get("role") == "user" and isinstance(m.get("content"), str):
                dicho.insert(0, m["content"])
        texto = " ".join(dicho)
        return texto.replace(NO_SE_OYO, " ").strip() or NO_SE_OYO

    async def process_frame(self, frame: Frame, direction: FrameDirection) -> None:
        await super().process_frame(frame, direction)
        if not isinstance(frame, LLMContextFrame) or direction != FrameDirection.DOWNSTREAM:
            await self.push_frame(frame, direction)
            return
        texto = self._persona(frame.context)
        permitido = await self._modelo_disponible()
        t = time.perf_counter()
        if self._libro is None:
            d = Decision("modelo") if permitido else Decision("no_se", ("Todavía no tengo respuestas cargadas.",))
        else:
            d = self._libro.decidir(texto, self._charla, modelo=permitido)
        await self._al_decidir(d, texto, (time.perf_counter() - t) * 1000)
        if d.tipo == "modelo":
            # Solo lo último: releer toda la charla a ~23 tokens por segundo demoraría más que pensar la respuesta.
            corto = LLMContext()
            for m in frame.context.get_messages()[-3:]:
                corto.add_message(m)
            await self.push_frame(LLMContextFrame(context=corto))
            return
        await self.push_frame(LLMFullResponseStartFrame())
        for oracion in d.oraciones:
            await self.push_frame(AggregatedTextFrame(oracion, "sentence"))
        await self.push_frame(LLMFullResponseEndFrame())


class PiperConGrabaciones(PiperTTSService):
    """Piper, pero si la oración ya está grabada en el libro suena al tiro, sin calcularla de nuevo."""

    def __init__(self, *, grabaciones: Path | None, voz: str, **kwargs) -> None:
        super().__init__(**kwargs)
        self._grabaciones, self._voz_id = grabaciones, voz

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame, None]:
        archivo = self._grabaciones / f"{clave_audio(text, self._voz_id)}.wav" if self._grabaciones else None
        if archivo is None or not archivo.exists():
            async for frame in super().run_tts(text, context_id):
                yield frame
            return
        datos = await asyncio.to_thread(archivo.read_bytes)

        async def entero() -> AsyncIterator[bytes]:
            yield datos

        logger.debug("Oración ya grabada")
        async for frame in self._stream_audio_frames_from_iterator(
            entero(), strip_wav_header=True, context_id=context_id
        ):
            await self.stop_ttfb_metrics()
            yield frame
