"""Conversa con el robot con una voz de computador y mide cuánto demora en contestar. No necesita navegador ni micrófono.

En el servidor, desde servidor/simulador (nadie más puede estar conversando: hay una conversación a la vez):
    sudo docker compose exec -T voz python - < herramientas/medir_voz.py                    20 turnos, solo con fichas
    sudo docker compose exec -T voz python - --modo completo < herramientas/medir_voz.py    deja hablar al modelo

Meta (RNF-05): la mitad de los turnos bajo 3 s y el 90 % bajo 5 s. El tiempo lo mide el servidor, desde que la persona
calla hasta que sale la voz del robot; no cuenta la red ni el navegador. La voz sintética se entiende mejor que una
persona en una feria: estos tiempos sirven para comparar, no para prometer.
"""

import argparse
import asyncio
import io
import json
import os
import statistics
import sys
import wave
from pathlib import Path

import numpy as np
import websockets
from piper_tts import PiperVoice

sys.path.insert(0, "/app")
from libro import Charla  # noqa: E402
from publicar_libro import LIBROS, leer_publicado  # noqa: E402

PREGUNTAS = [
    "Hola, ¿cómo te llamas?",
    "¿Qué es el péndulo?",
    "¿Cómo funciona el péndulo?",
    "¿Puedes mover el péndulo?",
    "¿Quién te construyó?",
    "¿Qué proyectos hay en el laboratorio?",
    "¿Cuánto cuesta el péndulo?",
    "Apaga la luz",
    "¿De qué estás hecho?",
    "¿Quién ganó el mundial?",
    "¿Qué puedes hacer?",
    "¿Para qué sirve el péndulo?",
    "¿Qué pasa si falla el péndulo?",
    "¿Qué es el laboratorio?",
    "¿Cuántos años tienes?",
    "Prende el computador",
    "¿Cómo funcionas?",
    "¿Qué hora es?",
    "Muchas gracias",
    "Chao, nos vemos",
]
HZ, BLOQUE = 16000, 320


def grabar(voz: PiperVoice, texto: str) -> bytes:
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        voz.synthesize_wav(texto, w)
    b.seek(0)
    with wave.open(b) as w:
        x, hz = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float), w.getframerate()
    y = np.interp(np.arange(0, len(x), hz / HZ), np.arange(len(x)), x).astype(np.int16)
    return y.tobytes()


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--modo", choices=("solo_libro", "completo"), default="solo_libro")
    p.add_argument("--turnos", type=int, default=20)
    p.add_argument("--pregunta", action="append", help="una frase propia; se puede repetir la opción")
    a = p.parse_args()
    voz = PiperVoice.load(Path("/modelos/piper") / f"{os.environ.get('TTS_VOZ', 'es_ES-davefx-medium')}.onnx")
    libro = leer_publicado(LIBROS).libro
    preguntas = a.pregunta or [PREGUNTAS[i % len(PREGUNTAS)] for i in range(a.turnos)]
    audios = [grabar(voz, t) for t in preguntas]
    url = f"ws://127.0.0.1:{os.environ.get('VOZ_PUERTO', '8093')}/ws/voz?modo={a.modo}"
    cola: asyncio.Queue = asyncio.Queue()
    eventos: asyncio.Queue = asyncio.Queue()

    async with websockets.connect(url, max_size=None) as ws:

        async def microfono() -> None:  # un bloque cada 20 ms, con silencio cuando nadie habla
            reloj, t, pendiente = asyncio.get_running_loop(), asyncio.get_running_loop().time(), b""
            while True:
                if not pendiente and not cola.empty():
                    pendiente = cola.get_nowait()
                trozo, pendiente = pendiente[: BLOQUE * 2], pendiente[BLOQUE * 2 :]
                await ws.send(trozo.ljust(BLOQUE * 2, b"\0"))
                t += BLOQUE / HZ
                await asyncio.sleep(max(0, t - reloj.time()))

        async def oido() -> None:
            async for m in ws:
                if isinstance(m, str):
                    eventos.put_nowait(json.loads(m))

        tareas = [asyncio.create_task(microfono()), asyncio.create_task(oido())]
        async with asyncio.timeout(30):  # como la página: se habla cuando el robot avisa que está listo
            while (await eventos.get()).get("estado") != "atencion":
                pass
        filas, distintas, charla = [], 0, Charla()
        for texto, audio in zip(preguntas, audios, strict=True):
            while not eventos.empty():
                eventos.get_nowait()
            espera = libro.decidir(texto, charla, modelo=a.modo == "completo")
            cola.put_nowait(audio)
            oyo, ruta, ms, hablo = "", {}, None, False
            try:
                async with asyncio.timeout(45):
                    while True:
                        e = await eventos.get()
                        if e["tipo"] == "texto" and e["quien"] == "persona":
                            oyo += " " + e["texto"]
                        elif e["tipo"] == "ruta":
                            ruta = e
                        elif e["tipo"] == "latencia":
                            ms = e["ms"]
                        elif e["tipo"] == "estado":
                            hablo = hablo or e["estado"] == "hablando"
                            if hablo and e["estado"] == "atencion":
                                break
            except TimeoutError:
                pass
            igual = (ruta.get("ruta"), ruta.get("ficha")) == (espera.tipo, espera.ficha)
            distintas += not igual
            filas.append((ruta.get("ruta", "sin respuesta"), ms))
            print(
                f"{ms or '—':>6} ms  {ruta.get('ruta', '—'):<9} {ruta.get('ficha') or '':<24} «{texto}» → oyó «{oyo.strip()}»"
                f"{'' if igual else f'   ✗ escrita daba {espera.tipo} {espera.ficha}'}",
                flush=True,
            )
            await asyncio.sleep(0.8)
        for t in tareas:
            t.cancel()

    for nombre, ms in [
        ("todos", [m for _, m in filas if m]),
        *((r, [m for q, m in filas if q == r and m]) for r in sorted({r for r, _ in filas})),
    ]:
        if ms:
            ms.sort()
            p90 = ms[min(len(ms) - 1, int(np.ceil(0.9 * len(ms))) - 1)]
            print(
                f"{nombre}: {len(ms)} turnos · mediana {statistics.median(ms) / 1000:.2f} s · 90 % bajo {p90 / 1000:.2f} s · peor {ms[-1] / 1000:.2f} s"
            )
    print(
        f"Sin respuesta: {sum(m is None for _, m in filas)} · contestó distinto que con la pregunta escrita: {distintas} de {len(filas)}"
    )


asyncio.run(main())
