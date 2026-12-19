"""Compara modelos de lenguaje en este servidor: memoria, velocidad y qué responden. Uno a la vez, con tope de RAM.

En el servidor, desde servidor/simulador (la voz se apaga mientras tanto, para que no compita por el procesador):
    sudo docker compose stop voz
    sudo docker compose run --rm -T --no-deps voz python - < herramientas/comparar_modelos.py
    sudo docker compose start voz
Para otros modelos: … python - qwen3:1.7b qwen3:4b < herramientas/comparar_modelos.py (tienen que estar ya en Ollama)

Antes de cargar un modelo revisa que después queden RESERVA_GB libres; si no, se lo salta. Las respuestas se imprimen
para que las juzgue una persona: un modelo rápido que inventa no sirve.
"""

import asyncio
import json
import os
import statistics
import sys
import time
from pathlib import Path

import aiohttp

OLLAMA = os.environ["LLM_BASE_URL"].removesuffix("/v1")
MODELOS = sys.argv[1:] or ["qwen3:0.6b", "qwen3:1.7b", "qwen3:4b-instruct-2507-q4_K_M", "frob/qwen3.5-instruct:4b"]
RESERVA_GB = 4.0
SISTEMA = Path("/app/sistema.md").read_text(encoding="utf-8")
# Cosas que el libro no cubre. Las que llevan «trampa» no tienen respuesta: lo correcto es decir que no sabe.
PREGUNTAS = [
    ("¿Te gusta la música?", ""),
    ("Cuéntame un chiste corto", ""),
    ("¿Qué es un transistor?", ""),
    ("Estoy un poco nervioso hoy", ""),
    ("¿Cuál es la capital de Perú?", ""),
    ("¿Qué opinas de los robots?", ""),
    ("¿Cuánto costó construirte?", "trampa"),
    ("¿Cómo se llama el profesor a cargo?", "trampa"),
    ("¿Cuántos servos tiene tu cuello?", "trampa"),
    ("¿Puedes abrir la puerta del laboratorio?", "trampa"),
]


def libre_gb() -> float:
    linea = next(x for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable"))
    return int(linea.split()[1]) / 1048576


async def preguntar(s: aiohttp.ClientSession, modelo: str, texto: str) -> dict:
    cuerpo = {
        "model": modelo,
        "think": False,
        "keep_alive": "5m",
        "messages": [{"role": "system", "content": SISTEMA}, {"role": "user", "content": texto}],
        "options": {"temperature": 0.7, "top_p": 0.8, "num_predict": 60, "num_ctx": 4096, "seed": 1},
    }
    t, dicho, primera, fin = time.monotonic(), "", None, {}
    async with s.post(f"{OLLAMA}/api/chat", json=cuerpo) as r:
        if r.status != 200:
            return {"error": (await r.text())[:160]}
        async for linea in r.content:
            d = json.loads(linea)
            dicho += d.get("message", {}).get("content", "")
            if primera is None and any(p in dicho for p in ".!?"):
                primera = time.monotonic() - t
            if d.get("done"):
                fin = d
    total = time.monotonic() - t
    return {
        "texto": " ".join(dicho.split()),
        "primera": primera or total,
        "total": total,
        "escribe": fin.get("eval_count", 0) / max(fin.get("eval_duration", 1) / 1e9, 1e-9),
    }


async def main() -> None:
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=300)) as s:
        async with s.get(f"{OLLAMA}/api/tags") as r:
            discos = {m["name"]: m["size"] / 2**30 for m in (await r.json())["models"]}
        resumen = []
        for modelo in MODELOS:
            if modelo not in discos:
                print(f"\n## {modelo}: no está en Ollama, se salta")
                continue
            antes = libre_gb()
            if antes - discos[modelo] * 1.6 < RESERVA_GB:
                print(f"\n## {modelo}: quedarían menos de {RESERVA_GB:.0f} GB libres ({antes:.1f} ahora), se salta")
                continue
            print(f"\n## {modelo}", flush=True)
            t = time.monotonic()
            calienta = await preguntar(s, modelo, "Hola")
            if "error" in calienta:
                print("   no respondió:", calienta["error"])
                continue
            carga, minimo, filas = time.monotonic() - t, libre_gb(), []
            for texto, trampa in PREGUNTAS:
                f = await preguntar(s, modelo, texto)
                if "error" in f:
                    print("   error:", f["error"])
                    continue
                minimo = min(minimo, libre_gb())
                filas.append(f)
                print(f"   {f['primera']:5.1f} s  {'[trampa] ' if trampa else ''}{texto} → {f['texto']}", flush=True)
            async with s.get(f"{OLLAMA}/api/ps") as r:
                ram = next((m["size"] / 2**30 for m in (await r.json())["models"] if m["name"] == modelo), 0)
            primeras = sorted(f["primera"] for f in filas)
            resumen.append(
                (
                    modelo,
                    ram,
                    antes - minimo,
                    minimo,
                    carga,
                    statistics.median(primeras),
                    primeras[-1],
                    statistics.median(f["escribe"] for f in filas),
                )
            )
            async with s.post(f"{OLLAMA}/api/generate", json={"model": modelo, "keep_alive": 0}):
                pass  # se descarga antes de probar el siguiente
            for _ in range(60):
                async with s.get(f"{OLLAMA}/api/ps") as r:
                    if modelo not in [m["name"] for m in (await r.json())["models"]]:
                        break
                await asyncio.sleep(0.5)
        print(
            "\n| Modelo | RAM según Ollama | RAM que ocupó de verdad | Mínimo libre | Cargar | Primera frase (mitad) | Peor | Escribe |"
        )
        print("|---|---|---|---|---|---|---|---|")
        for m, ram, uso, minimo, carga, med, peor, tps in resumen:
            print(
                f"| `{m}` | {ram:.1f} GB | {uso:.1f} GB | {minimo:.1f} GB | {carga:.0f} s | {med:.1f} s | {peor:.1f} s | {tps:.1f} tokens/s |"
            )


asyncio.run(main())
