"""Prueba del filtro de eco y emojis (`LimpiarRespuesta` de bot.py) con frames armados a mano, sin LLM ni micrófono.

Necesita Pipecat, así que corre dentro del contenedor de voz. En el servidor, desde servidor/simulador/ (MQTT_PORT=9
para no quitarle la conexión MQTT al servicio, que usa el mismo nombre de cliente):

    sudo docker exec -i -e MQTT_PORT=9 -e LOG_LEVEL=WARNING -w /app inmoov-simulador-voz-1 python - < voz/probar_filtro.py

Termina con código 0 si pasan todos los casos. Los ecos son los que dijo qwen3:1.7b en el simulador el 18 dic.
"""

import asyncio

import bot
from pipecat.frames.frames import LLMFullResponseEndFrame, LLMFullResponseStartFrame, LLMTextFrame
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.tests.utils import run_test

# (caso, lo que dijo la persona, trozos que escribe el LLM, lo que debe decir el robot)
CASOS = [
    ("solo eco y emojis", "¿Qué hay en el laboratorio?", ["¿Qué hay", " en el laboratorio?", " 🧪🔧"], bot.RESPALDO),
    (
        "eco y respuesta",
        "Pues papayar.",
        ["Pues", " papayar.", " ¿Qué", " quieres", " que", " haga?"],
        "¿Qué quieres que haga?",
    ),
    ("eco parcial", "Hola, ¿cómo? Motería más.", ["Hola, ¿cómo?", " Me llamo", " InMoov."], "Me llamo InMoov."),
    ("sin eco", "Hola, ¿cómo te llamas?", ["Me", " llamo", " InMoov.", " ¿Y", " tú?"], "Me llamo InMoov. ¿Y tú?"),
    ("saludo de vuelta", "Hola", ["¡Hola!", " Soy", " InMoov."], "¡Hola! Soy InMoov."),
    ("emoji al final", "¿Puedes parpadear?", ["Sí,", " puedo.", " 😊"], "Sí, puedo. "),
    ("sin punto final", "¿Cómo te llamas?", ["Me llamo", " InMoov"], "Me llamo InMoov"),
]


async def main() -> int:
    fallas = 0
    for caso, persona, trozos, esperado in CASOS:
        contexto = LLMContext([{"role": "user", "content": persona}])
        enviar = [LLMFullResponseStartFrame(), *[LLMTextFrame(t) for t in trozos], LLMFullResponseEndFrame()]
        abajo, _ = await run_test(bot.LimpiarRespuesta(contexto), frames_to_send=enviar)
        tipos = [type(f).__name__ for f in abajo]
        dicho = "".join(f.text for f in abajo if isinstance(f, LLMTextFrame))
        # el texto va entre el inicio y el fin de la respuesta, como lo espera la voz
        orden = tipos[0] == "LLMFullResponseStartFrame" and tipos[-1] == "LLMFullResponseEndFrame"
        ok = dicho == esperado and orden
        fallas += not ok
        print(f"{'ok   ' if ok else 'FALLA'} {caso}: {dicho!r} (esperado {esperado!r}); {tipos}")
    print(f"{len(CASOS) - fallas} de {len(CASOS)} casos bien")
    return fallas


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
