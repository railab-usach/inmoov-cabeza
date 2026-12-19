"""Servicio de voz del simulador (ADR-0007 y ADR-0013): escucha, piensa y habla en español, todo en la CPU del servidor.

El navegador hace de micrófono y parlante de la Pi: manda audio PCM de 16 kHz por el WebSocket `/ws/voz` y recibe
la voz del robot en PCM de 24 kHz. En medio corre Pipecat:

    micrófono → VAD (Silero) y fin de turno (Smart Turn) → STT (Parakeet v3) → libro de respuestas (libro.py)
    → LLM, solo si el libro no alcanza y está permitido (Ollama) → limpieza (sin eco ni emojis) → TTS (grabado o Piper)

Con MODO=solo_libro (lo normal) el LLM no se usa: el robot contesta con fichas escritas o dice que no sabe
(docs/montaje.md). La página puede pedir `?modo=completo`, salvo que MODO_FIJO=1.

Además publica en MQTT el estado de la conversación (`inmoov/estado`: escuchando, pensando, hablando y, al terminar,
atencion; `reposo` y `atencion` por la cara los publica el borde, ADR-0011) y pide la expresión «pensando» si a los
0,3 s de que la persona calla el robot todavía no habla (ADR-0007). El LLM se cambia
con `LLM_BASE_URL` (por ejemplo, a la GPU de norea-node cuando esté libre) sin tocar el código.

Protocolo del WebSocket (un navegador a la vez; si entra otro, la conversación anterior se corta):
- navegador → servidor, binario: audio PCM de 16 bits, mono, 16 kHz (bloques de 20 ms).
- servidor → navegador, binario: la voz del robot, PCM de 16 bits, mono, 24 kHz.
- servidor → navegador, texto: {"tipo":"estado"|"texto"|"ruta"|"latencia"|"interrumpir", ...}.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import aiohttp
import paho.mqtt.client as mqtt
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from libro import NO_SE_OYO, Charla, Decision
from limpieza import RESPALDO, es_eco, primera_frase, sin_simbolos
from loguru import logger
from pipecat.audio.turn.smart_turn.base_smart_turn import SmartTurnParams
from pipecat.audio.turn.smart_turn.local_smart_turn_v3 import LocalSmartTurnAnalyzerV3
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import (
    AggregatedTextFrame,
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    Frame,
    InputAudioRawFrame,
    InterruptionFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
    OutputAudioRawFrame,
    OutputTransportMessageFrame,
    OutputTransportMessageUrgentFrame,
    TranscriptionFrame,
    TTSTextFrame,
    UserStartedSpeakingFrame,
    UserStoppedSpeakingFrame,
    VADUserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.observers.base_observer import BaseObserver, FramePushed
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.task import PipelineParams
from pipecat.pipeline.worker import PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.serializers.base_serializer import FrameSerializer
from pipecat.services.moonshine.stt import MoonshineSTTService, MoonshineSTTSettings
from pipecat.services.ollama.llm import OLLamaLLMService, OllamaLLMSettings
from pipecat.services.piper.tts import PiperTTSSettings
from pipecat.transcriptions.language import Language
from pipecat.transports.base_output import BaseOutputTransport
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport
from pipecat.turns.empty_user_turn import EmptyUserTurnConfig
from pipecat.turns.user_stop.turn_analyzer_user_turn_stop_strategy import TurnAnalyzerUserTurnStopStrategy
from pipecat.turns.user_turn_strategies import UserTurnStrategies
from pipecat.workers.runner import WorkerRunner
from pydantic import BaseModel, Field, StringConstraints
from publicar_libro import LIBROS, leer_publicado
from registro import Turno, guardar
from responder import LibroDeRespuestas, PiperConGrabaciones
from stt_parakeet import ParakeetSTTService, cargar

ENTRADA_HZ = 16000
SALIDA_HZ = 24000
PENSANDO_S = 0.3  # ADR-0007: a los 0,3 s sin respuesta, cara de «pensando»
SIN_RESPUESTA_S = 20.0  # si el LLM no responde, el robot vuelve a «atencion» en vez de quedar pensando
REFRESCO_LLM_S = 240.0  # Ollama descarga un modelo tras 5 min sin uso: se refresca cada 4 min mientras corre esto

LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
LLM_MODELO = os.environ.get("LLM_MODELO", "qwen3:1.7b")
LLM_MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", "60"))
MODO = os.environ.get("MODO", "solo_libro")  # solo_libro: el LLM no se usa; completo: charla lo que el libro no cubre
MODO_FIJO = os.environ.get("MODO_FIJO", "0") == "1"  # en una feria, 1: la página no puede cambiar el modo
LLM_MANTENER = os.environ.get("LLM_MANTENER", "1") == "1"  # tener el modelo cargado mientras el simulador corre
# Fin de turno: Smart Turn decide si la frase terminó; si duda, espera a lo más esto en silencio (por defecto 3 s).
FIN_TURNO_MAX_S = float(os.environ.get("FIN_TURNO_MAX_S", "1.5"))
# Silencio con que el VAD cierra un tramo de voz (Pipecat trae 0,2 s). Cada tramo se transcribe aparte: con 0,2 s,
# «¿cómo te llamas?» se partió a la mitad en 2 de 3 pruebas y el pedazo chico salió como «Motería más»; con 0,3 s,
# en 0 de 3 (18 dic, voz sintética).
VAD_PAUSA_S = float(os.environ.get("VAD_PAUSA_S", "0.3"))
# Voz a texto: «parakeet» (Parakeet TDT 0.6B v3 por sherpa-onnx, CC-BY-4.0) o «moonshine» (Moonshine small-es, más
# rápido pero con el triple de errores y licencia no comercial). Comparación del 18 dic en el ADR-0013.
STT_MOTOR = os.environ.get("STT_MOTOR", "parakeet")
STT_MODELO = os.environ.get("STT_MODELO", "small-streaming")  # solo para moonshine
TTS_VOZ = os.environ.get("TTS_VOZ", "es_ES-davefx-medium")
MODELOS = Path(os.environ.get("MODELOS_DIR", "/modelos"))
PARAKEET = MODELOS / "parakeet" / "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"
SISTEMA = Path(__file__).with_name("sistema.md").read_text(encoding="utf-8").strip()

# En INFO el registro no guarda nada de lo que dice la persona (ADR-0008); DEBUG muestra las transcripciones y los
# tiempos de cada paso, y es solo para diagnosticar.
logger.remove()
logger.add(sys.stderr, level=os.environ.get("LOG_LEVEL", "INFO").upper())


# ---------------------------------------------------------------------------- MQTT (estado y expresión)
class Mqtt:
    def __init__(self) -> None:
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="inmoov-voz-sim")
        self.c.reconnect_delay_set(min_delay=1, max_delay=10)
        self.c.connect_async(os.environ.get("MQTT_HOST", "127.0.0.1"), int(os.environ.get("MQTT_PORT", "1884")))
        self.c.loop_start()

    def publicar(self, tema: str, datos: dict, retener: bool = False) -> None:
        carga = {"v": 1, "t": int(time.time() * 1000), **datos}
        self.c.publish(tema, json.dumps(carga, separators=(",", ":")), qos=1, retain=retener)


MQTT = Mqtt()


# ---------------------------------------------------------------------------- formato del WebSocket
class SerializadorPCM(FrameSerializer):
    """Audio crudo en binario y eventos en JSON: lo más simple de leer desde JavaScript (y, más adelante, desde la Pi)."""

    def __init__(self) -> None:
        super().__init__(FrameSerializer.InputParams(audio_in_sample_rate=ENTRADA_HZ, audio_out_sample_rate=SALIDA_HZ))

    async def serialize(self, frame: Frame) -> list[str | bytes]:
        if isinstance(frame, InterruptionFrame):
            await self._reset_audio_out()
            return [json.dumps({"tipo": "interrumpir"})]
        if isinstance(frame, OutputAudioRawFrame):
            datos = await self._resample_audio_out(frame)
            return [datos] if datos else []
        if isinstance(frame, (OutputTransportMessageFrame, OutputTransportMessageUrgentFrame)):
            if self.should_ignore_frame(frame):
                return []
            return [json.dumps(frame.message, ensure_ascii=False)]
        return []

    async def deserialize(self, data: str | bytes) -> list[Frame]:
        if isinstance(data, bytes):
            audio = await self._resample_audio_in(data)
            if not audio:
                return []
            return [InputAudioRawFrame(audio=audio, num_channels=1, sample_rate=self._sample_rate)]
        return []  # el navegador no manda texto por ahora


# ---------------------------------------------------------------------------- pantalla para el público
class Pantallas:
    """Las teles que muestran el gemelo (web/equipo/pantalla.html). Solo miran: no oyen ni cortan la conversación.

    Reciben el estado y lo que dice el robot, nunca lo que dijo la persona: en una feria lo vería todo el mundo.
    """

    def __init__(self) -> None:
        self.abiertas: set[WebSocket] = set()
        self.estado = "reposo"

    async def mandar(self, mensaje: dict) -> None:
        if mensaje["tipo"] == "estado":
            self.estado = mensaje["estado"]
        for ws in list(self.abiertas):
            try:
                await asyncio.wait_for(ws.send_json(mensaje), 0.5)
            except Exception:  # se cerró o no responde: una tele lenta no puede atrasar al robot
                self.abiertas.discard(ws)


PANTALLAS = Pantallas()


# ---------------------------------------------------------------------------- estados de la conversación
class Estados(BaseObserver):
    """Mira los frames que pasan y avisa al navegador y a MQTT: escuchando, pensando, hablando, textos y latencia.

    Un mismo frame pasa por varios procesadores y algunos eventos salen en las dos direcciones: por eso se cuentan
    solo los que bajan (downstream) y una vez cada uno.
    """

    TIPOS = (
        UserStartedSpeakingFrame,
        UserStoppedSpeakingFrame,
        VADUserStartedSpeakingFrame,
        VADUserStoppedSpeakingFrame,
        TranscriptionFrame,
        TTSTextFrame,
        BotStartedSpeakingFrame,
        BotStoppedSpeakingFrame,
    )

    def __init__(self) -> None:
        super().__init__()
        self.task: PipelineWorker | None = None
        self.sesion = uuid.uuid4().hex[:8]
        self.turno: Turno | None = None  # el turno en curso, hasta que se guarda
        self.expresion = "neutra"
        self._n = 0
        self._vistos: set[int] = set()
        self._estado = ""
        self._callo_en: float | None = None  # hora (time.time) en que la persona dejó de hablar
        self._timer: asyncio.Task | None = None
        self._robot: list[str] = []
        self._envios: set[asyncio.Task] = set()

    async def _avisar(self, mensaje: dict) -> None:
        if self.task is not None:
            await self.task.queue_frames([OutputTransportMessageUrgentFrame(message=mensaje)])

    def _a_pantallas(self, mensaje: dict) -> None:
        if PANTALLAS.abiertas or mensaje["tipo"] == "estado":
            tarea = asyncio.create_task(PANTALLAS.mandar(mensaje))  # aparte: la voz no espera a la tele
            self._envios.add(tarea)
            tarea.add_done_callback(self._envios.discard)

    async def estado(self, estado: str) -> None:
        if estado == self._estado:
            return
        self._estado = estado
        MQTT.publicar("inmoov/estado", {"estado": estado}, retener=True)
        await self._avisar({"tipo": "estado", "estado": estado})
        self._a_pantallas({"tipo": "estado", "estado": estado})

    async def _pensando(self, espera: float) -> None:
        await asyncio.sleep(espera)
        MQTT.publicar("inmoov/expresion", {"nombre": "pensando", "intensidad": 0.8, "ms": 400})
        await self.estado("pensando")
        await asyncio.sleep(SIN_RESPUESTA_S)
        logger.warning("El robot no respondió en 20 s: vuelve a atención")
        MQTT.publicar("inmoov/expresion", {"nombre": "neutra", "intensidad": 1.0, "ms": 400})
        await self.estado("atencion")

    async def decidio(self, d: Decision, texto: str, ms: float, modo: str, libro: str) -> None:
        """El libro eligió qué hacer: se anota (sin el texto) y se le avisa a la página para poder revisarlo."""
        await self.cerrar_turno()
        self._n += 1
        self.expresion = d.expresion
        self.turno = Turno(
            sesion=self.sesion,
            turno=self._n,
            modo=modo,
            libro=libro,
            modelo=LLM_MODELO if d.tipo == "modelo" else "",
            ruta=d.tipo,
            ficha_1=d.ficha,
            puntaje_1=d.puntaje,
            ficha_2=d.segunda,
            puntaje_2=d.puntaje_2,
            n_palabras=len(texto.split()),
            ms_voz=round((time.time() - self._callo_en) * 1000) if self._callo_en is not None else None,
            ms_busqueda=round(ms, 2),
        )
        await self._avisar({"tipo": "ruta", "ruta": d.tipo, "ficha": d.ficha, "puntaje": d.puntaje, "libro": libro})

    async def cerrar_turno(self) -> None:
        turno, self.turno = self.turno, None
        if turno is not None:
            try:
                await asyncio.to_thread(guardar, turno)
            except Exception as e:  # sin registro el robot igual conversa
                logger.warning(f"No se pudo registrar el turno: {e}")

    def _parar_timer(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    async def on_push_frame(self, data: FramePushed) -> None:
        f = data.frame
        if not isinstance(f, self.TIPOS) or data.direction != FrameDirection.DOWNSTREAM or f.id in self._vistos:
            return
        if isinstance(f, TTSTextFrame) and not isinstance(data.source, BaseOutputTransport):
            return  # se cuenta al salir del parlante: con audio grabado, la voz lo entrega entero antes de que suene
        self._vistos.add(f.id)
        if len(self._vistos) > 5000:
            self._vistos.clear()

        if isinstance(f, (UserStartedSpeakingFrame, VADUserStartedSpeakingFrame)):
            if self.turno is not None and self._estado == "hablando":
                self.turno.interrumpida = 1
            # también tras una pausa a media frase: si ya mostraba «pensando», vuelve a escuchar
            self._parar_timer()
            await self.estado("escuchando")
        elif isinstance(f, VADUserStoppedSpeakingFrame):
            # El VAD confirma el silencio `stop_secs` después: la persona calló antes.
            self._callo_en = f.timestamp - f.stop_secs
        elif isinstance(f, UserStoppedSpeakingFrame):
            # Terminó el turno (Smart Turn o el silencio máximo). Recién aquí «pensando»: en una pausa a media frase
            # la cara no debe cambiar. Los 0,3 s se cuentan desde que la persona calló; si ya pasaron, es inmediato.
            pasado = time.time() - self._callo_en if self._callo_en is not None else 0.0
            self._parar_timer()
            self._timer = asyncio.create_task(self._pensando(max(0.0, PENSANDO_S - pasado)))
        elif isinstance(f, TranscriptionFrame):
            texto = "…" if f.text == NO_SE_OYO else f.text
            await self._avisar({"tipo": "texto", "quien": "persona", "texto": texto})
        elif isinstance(f, TTSTextFrame):
            self._robot.append(f.text)
            self._a_pantallas({"tipo": "dice", "texto": f.text})
        elif isinstance(f, BotStartedSpeakingFrame):
            self._parar_timer()
            MQTT.publicar("inmoov/expresion", {"nombre": self.expresion, "intensidad": 1.0, "ms": 400})
            await self.estado("hablando")
            if self._callo_en is not None:
                ms = round((time.time() - self._callo_en) * 1000)
                logger.info(f"Latencia del turno: {ms} ms desde que la persona calló hasta que el robot habla")
                if self.turno is not None:
                    self.turno.ms_total = ms
                await self._avisar({"tipo": "latencia", "ms": ms})
                self._callo_en = None
        elif isinstance(f, BotStoppedSpeakingFrame):
            if self._robot:
                await self._avisar({"tipo": "texto", "quien": "robot", "texto": " ".join(self._robot)})
                self._robot = []
            await self.cerrar_turno()
            await self.estado("atencion")


# ---------------------------------------------------------------------------- respuesta limpia
class LimpiarRespuesta(FrameProcessor):
    """Entre el LLM y la voz: quita emojis y asteriscos y, si la respuesta parte repitiendo lo que dijo la persona,
    quita esa parte (qwen3:1.7b lo hace a veces aunque el prompt lo prohíba; reglas en limpieza.py).

    Lo que sale de aquí es lo que el robot dice, lo que muestra la página y lo que queda en el historial, así el modelo
    no ve sus ecos anteriores y no los imita. No agrega espera: la voz igual junta la primera oración completa antes de
    hablar, y aquí se retiene solo esa oración.
    """

    def __init__(self, contexto: LLMContext) -> None:
        super().__init__()
        self._contexto = contexto
        self._espera: list[LLMTextFrame] | None = None  # trozos de la primera oración; None = ya se decidió
        self._en_respuesta = False
        self._dijo = False  # si en esta respuesta ya salió algo que decir

    def _persona(self) -> str:
        """Lo último que dijo la persona (el agregador ya lo puso en el historial antes de llamar al LLM)."""
        for m in reversed(self._contexto.get_messages()):
            if m.get("role") == "user":
                contenido = m.get("content")
                return contenido if isinstance(contenido, str) else ""
        return ""

    async def _soltar(self, frame: LLMTextFrame, texto: str) -> None:
        if not texto:
            return
        self._dijo = self._dijo or bool(texto.strip())
        frame.text = texto  # el mismo frame: conserva cómo el LLM marca los espacios entre trozos
        await self.push_frame(frame)

    async def _decidir(self, final: bool = False) -> None:
        trozos, self._espera = self._espera, None
        if not trozos:
            return
        texto = "".join(t.text for t in trozos)
        corte = primera_frase(texto, final=final)
        if corte is not None and es_eco(corte[0], self._persona()):
            logger.info("El LLM partió repitiendo lo que dijo la persona: esa parte no se dice")
            texto = corte[1].lstrip()
        await self._soltar(trozos[0], texto)

    async def process_frame(self, frame: Frame, direction: FrameDirection) -> None:
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMFullResponseStartFrame):
            self._espera, self._en_respuesta, self._dijo = [], True, False
        elif isinstance(frame, LLMTextFrame):
            frame.text = sin_simbolos(frame.text)
            if self._espera is None:
                await self._soltar(frame, frame.text)
                return
            self._espera.append(frame)
            junto = "".join(t.text for t in self._espera)
            if primera_frase(junto) is not None or len(junto) > 300:  # 300: no esperar sin fin una oración
                await self._decidir()
            return
        elif isinstance(frame, AggregatedTextFrame):
            self._dijo = True  # una oración del libro: ya viene revisada y no pasa por el filtro de eco
        elif isinstance(frame, LLMFullResponseEndFrame) and self._en_respuesta:
            await self._decidir(final=True)
            if not self._dijo:
                await self.push_frame(LLMTextFrame(RESPALDO))
            self._en_respuesta = False
        elif isinstance(frame, InterruptionFrame):
            self._espera, self._en_respuesta = None, False
        await self.push_frame(frame, direction)


# ---------------------------------------------------------------------------- LLM en memoria
async def cargar_llm(sesion: aiohttp.ClientSession) -> None:
    """Carga el modelo en Ollama y le hace leer el prompt de sistema, que queda guardado (caché de prefijo).

    Medido el 18 dic en el Xeon: cargar qwen3:1.7b en frío tarda ~12 s y leer el prompt de sistema (274 tokens a
    ~21 tok/s) otros ~14 s. Con esto el primer turno solo lee lo que dijo la persona.
    """
    if not LLM_BASE_URL.endswith("/v1"):
        return  # otro servidor compatible con OpenAI: no se sabe cómo precargarlo
    url = LLM_BASE_URL.removesuffix("/v1") + "/api/chat"
    cuerpo = {
        "model": LLM_MODELO,
        "messages": [{"role": "system", "content": SISTEMA}, {"role": "user", "content": "Hola"}],
        "stream": False,
        "think": False,
        "keep_alive": "10m",
        "options": {"num_predict": 1},
    }
    try:
        t = time.monotonic()
        async with sesion.post(url, json=cuerpo, timeout=aiohttp.ClientTimeout(total=180)) as r:
            await r.read()
            nivel = "info" if r.status == 200 else "warning"
            logger.log(nivel.upper(), f"LLM {LLM_MODELO}: precarga {r.status} en {time.monotonic() - t:.1f} s")
    except (aiohttp.ClientError, TimeoutError) as e:  # sin Ollama igual se conversa: el error se ve en el turno
        logger.warning(f"No se pudo precargar el LLM en {url}: {e}")


async def llm_vivo() -> bool:
    """¿Contesta el servidor del LLM? Si no, el robot sigue solo con el libro."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=0.5)) as sesion:
            async with sesion.get(f"{LLM_BASE_URL}/models") as r:
                return r.status == 200
    except (aiohttp.ClientError, TimeoutError):
        return False


async def mantener_llm() -> None:
    async with aiohttp.ClientSession() as sesion:
        while True:
            await cargar_llm(sesion)
            await asyncio.sleep(REFRESCO_LLM_S)


# ---------------------------------------------------------------------------- una conversación
async def conversar(ws: WebSocket, modo: str) -> None:
    publicado = await asyncio.to_thread(leer_publicado, LIBROS)  # en cada conversación: así un libro nuevo entra solo
    version = publicado.libro.version if publicado else ""
    logger.info(f"Modo {modo}, libro {version or 'sin publicar'}")
    transporte = FastAPIWebsocketTransport(
        websocket=ws,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            add_wav_header=False,
            serializer=SerializadorPCM(),
        ),
    )
    if STT_MOTOR == "moonshine":
        stt = MoonshineSTTService(settings=MoonshineSTTSettings(model=STT_MODELO, language=Language.ES))
    else:
        stt = ParakeetSTTService(carpeta=PARAKEET)
    llm = OLLamaLLMService(
        base_url=LLM_BASE_URL,
        # qwen3 «piensa» antes de responder si no se le dice: medido el 18 dic, gasta los 80 primeros tokens en eso
        # y no alcanza a decir nada. «reasoning_effort: none» lo apaga por la API estándar.
        settings=OllamaLLMSettings(
            model=LLM_MODELO,
            system_instruction=SISTEMA,
            temperature=0.7,  # 0,7 y 0,8 es lo que Qwen recomienda sin razonar (0,6 y 0,95 son para razonar)
            top_p=0.8,
            max_tokens=LLM_MAX_TOKENS,
            extra={"reasoning_effort": "none"},
        ),
    )
    tts = PiperConGrabaciones(
        grabaciones=publicado.audio if publicado else None,
        voz=TTS_VOZ,
        download_dir=MODELOS / "piper",
        settings=PiperTTSSettings(voice=TTS_VOZ),
    )
    fin_de_turno = TurnAnalyzerUserTurnStopStrategy(
        turn_analyzer=LocalSmartTurnAnalyzerV3(params=SmartTurnParams(stop_secs=FIN_TURNO_MAX_S))
    )
    contexto = LLMContext()
    agregadores = LLMContextAggregatorPair(
        contexto,
        user_params=LLMUserAggregatorParams(
            vad_analyzer=SileroVADAnalyzer(params=VADParams(stop_secs=VAD_PAUSA_S)),
            user_turn_strategies=UserTurnStrategies(stop=[fin_de_turno]),
            # Un ruido que corta al robot: Pipecat llamaría al LLM con una instrucción en inglés. Con esto, el libro lo
            # reconoce y pide que repitan.
            empty_user_turn=EmptyUserTurnConfig(interrupted_prompt=NO_SE_OYO),
        ),
    )
    estados = Estados()

    async def al_decidir(d: Decision, texto: str, ms: float) -> None:
        await estados.decidio(d, texto, ms, modo, version)

    async def modelo_disponible() -> bool:
        return modo == "completo" and await llm_vivo()

    tarea = PipelineWorker(
        Pipeline(
            [
                transporte.input(),
                stt,
                agregadores.user(),
                LibroDeRespuestas(publicado.libro if publicado else None, al_decidir, modelo_disponible),
                llm,
                LimpiarRespuesta(contexto),
                tts,
                transporte.output(),
                agregadores.assistant(),
            ]
        ),
        params=PipelineParams(audio_in_sample_rate=ENTRADA_HZ, audio_out_sample_rate=SALIDA_HZ, enable_metrics=True),
        observers=[estados],
        enable_rtvi=False,
        idle_timeout_secs=600,
    )
    estados.task = tarea

    @transporte.event_handler("on_client_connected")
    async def al_entrar(_transporte, _cliente):
        await estados.estado("atencion")

    @transporte.event_handler("on_client_disconnected")
    async def al_salir(_transporte, _cliente):
        await tarea.cancel()

    SESION["tarea"] = tarea
    corredor = WorkerRunner(handle_sigint=False)
    await corredor.add_workers(tarea)
    try:
        await corredor.run()
    finally:
        await estados.cerrar_turno()
        if SESION["tarea"] is tarea:
            SESION["tarea"] = None


# ---------------------------------------------------------------------------- servidor web
@asynccontextmanager
async def vida(_app: FastAPI) -> AsyncIterator[None]:
    if STT_MOTOR != "moonshine":
        await asyncio.to_thread(cargar, PARAKEET)  # al encender, no en la primera conversación
    usa_llm = MODO == "completo" or not MODO_FIJO  # en feria con solo_libro no se carga: son casi 2 GB de RAM
    refresco = asyncio.create_task(mantener_llm()) if LLM_MANTENER and usa_llm else None
    yield
    if refresco is not None:
        refresco.cancel()


app = FastAPI(title="Voz del simulador InMoov", lifespan=vida)
SESION: dict[str, PipelineWorker | None] = {"tarea": None}


@app.get("/salud")
async def salud() -> JSONResponse:
    """Cada pieza por separado. 503 solo si el robot no puede contestar nada: ni con el libro ni con el LLM."""
    publicado, vivo = await asyncio.gather(asyncio.to_thread(leer_publicado, LIBROS), llm_vivo())
    piezas = {
        "modo": MODO,
        "voz_a_texto": STT_MOTOR,  # se carga antes de que este servidor empiece a responder
        "libro": publicado.libro.version if publicado else None,
        "fichas": len(publicado.libro.fichas) if publicado else 0,
        "maquetas": publicado.maquetas if publicado else 0,
        "modelo": LLM_MODELO if vivo else None,
        "mensajes": MQTT.c.is_connected(),
    }
    responde = bool(publicado) or (MODO == "completo" and vivo)
    falta = not publicado or not piezas["mensajes"] or (MODO == "completo" and not vivo)
    estado = "caido" if not responde else "degradado" if falta else "ok"
    return JSONResponse({"estado": estado, **piezas}, status_code=200 if responde else 503)


class Frases(BaseModel):
    frases: list[Annotated[str, StringConstraints(max_length=300)]] = Field(max_length=200)
    seguidas: bool = False  # True: es una sola charla, y «¿y cómo funciona?» se entiende por la frase anterior


@app.post("/probar")
async def probar(pedido: Frases) -> dict:
    """Qué contestaría el robot si le dijeran esto, sin voz (web/equipo/). No se guarda nada."""
    publicado = await asyncio.to_thread(leer_publicado, LIBROS)
    if publicado is None:
        return {"libro": None, "respuestas": []}
    libro, charla, salida = publicado.libro, Charla(), []
    for frase in pedido.frases:
        d = libro.decidir(frase, charla if pedido.seguidas else Charla())
        ficha = libro.fichas.get(d.ficha) if d.ficha else None
        salida.append(
            {
                "frase": frase,
                "ruta": d.tipo,
                "ficha": d.ficha,
                "puntaje": round(d.puntaje, 2),
                "dice": " ".join(d.oraciones),
                "maqueta": bool(ficha and ficha.estado == "maqueta" and d.tipo in ("ficha", "mas")),
            }
        )
    return {"libro": libro.version, "respuestas": salida}


@app.websocket("/ws/pantalla")
async def ws_pantalla(ws: WebSocket) -> None:
    await ws.accept()
    await ws.send_json({"tipo": "estado", "estado": PANTALLAS.estado})
    PANTALLAS.abiertas.add(ws)
    try:
        while True:
            await ws.receive_text()  # no manda nada: sirve para saber cuándo se fue
    except WebSocketDisconnect:
        pass
    finally:
        PANTALLAS.abiertas.discard(ws)


@app.websocket("/ws/voz")
async def ws_voz(ws: WebSocket) -> None:
    await ws.accept()
    anterior = SESION["tarea"]
    if anterior is not None:
        logger.info("Llegó otro navegador: se corta la conversación anterior")
        await anterior.cancel()
    logger.info("Conversación nueva")
    try:
        pedido = ws.query_params.get("modo")
        await conversar(ws, MODO if MODO_FIJO or pedido not in ("solo_libro", "completo") else pedido)
    finally:
        await PANTALLAS.mandar({"tipo": "estado", "estado": "reposo"})
        logger.info("Conversación terminada")


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=os.environ.get("VOZ_HOST", "127.0.0.1"),
        port=int(os.environ.get("VOZ_PUERTO", "8093")),
        log_level="info",
    )
