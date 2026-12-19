---
title: "ADR-0007: voz y conversación"
date: 2026-11-24
estado: propuesta
tags: [adr, voz, llm, stt, tts]
---
# ADR-0007: voz y conversación

- **Estado:** propuesta. Rehecha el 24 nov según la [revisión de arquitectura](../revision-arquitectura.md); el código anterior queda fuera.
- **Propone:** Camilo (auditoría y revisión de arquitectura del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** chat del equipo del 17 y 18 nov. Balter armó voz → texto → texto → voz en un notebook; las librerías que usó están **no verificadas** porque el código no está en git. El 24 nov (tarde) se leyó por SSH el código que está en `hp-node-01`: `~/serverinmoov/cerebro_inmoov_v7.py` y `~/inmoov_cliente_hp.py` (ver «Revisión del código»). Del Mac en casa a `hp-node-01` hay unos 195 ms, por relay (24 nov).

## Contexto
Un turno de conversación tiene cuatro pasos:
1. Detectar que la persona terminó de hablar (VAD).
2. Pasar la voz a texto (STT).
3. Pensar la respuesta (LLM).
4. Hablar (TTS).

Lo que importa es cuánto tarda el robot en **empezar** a hablar. Un notebook no está prendido 24/7 y es de un integrante, así que no sirve como pieza fija del robot.

## Opciones de dónde corre
| Opción | A favor | En contra |
|---|---|---|
| Notebook de un integrante (hoy) | Ya funciona | No está siempre; se va con su dueño |
| `hp-node-01` en CPU | Es del lab y está 24/7 | Sin AVX2: el LLM y el STT van lentos (medido el 18 dic: ver «Lo medido en el simulador») |
| norea-node (GTX 1060), compartido por Tailscale | Rápido; sirve aunque siga en la casa de Camilo (unos 0,2–0,4 s extra por turno) | Depende de un equipo personal |

## Opciones de motor del turno
Lo difícil de una conversación no son los modelos, sino el turno: saber cuándo la persona terminó, empezar a hablar antes de tener la respuesta completa y callarse si lo interrumpen.

| Opción | A favor | En contra |
|---|---|---|
| Turno propio en el [orquestador](../especificaciones/orquestador.md) (FastAPI + MQTT) | Se aprende todo; control total | Lo más difícil (interrupciones, fin de turno, *streaming*) lo resolveríamos solos |
| **Pipecat 1.17.0** (BSD-2-Clause, Python ≥ 3.11) | Ya resuelve *streaming*, interrupciones y fin de turno con Smart Turn; los servicios de STT, LLM y TTS son intercambiables | Cambia rápido (de la 1.3 en mayo a la 1.17 en noviembre de 2026): hay que fijar la versión |
| `speech-to-speech` 1.1.0 de Hugging Face (Apache-2.0) | Es la cascada que usa Reachy Mini en modo local; expone la API *Realtime* por WebSocket | Su configuración recomendada usa GPU; en CPU está **no verificado** |

## Opciones de librerías
| Paso | Candidatas (versión al 24 nov) | Nota |
|---|---|---|
| VAD y fin de turno | silero-vad 6.3 + Smart Turn v3.2 (8 MB, CPU, con español) | En el servidor, sobre el audio continuo de la Pi |
| STT | Parakeet TDT 0.6B v3 · Canary 180M flash · Whisper `small`, los tres por sherpa-onnx 2.0.3 (Apache-2.0); whisper.cpp 1.9.6 y faster-whisper 1.2.1 de respaldo | Gana la que mejor rinda en el Xeon sin AVX2; Parakeet es la favorita |
| LLM | Ollama con la API estándar ([ADR-0004 del servidor](https://github.com/railab-usach/railab-servidor/blob/main/docs/decisiones/0004-servidor-llm.md)) | El modelo se elige midiendo |
| TTS | Voces de Piper en español (es_ES, es_MX, es_AR) y Kokoro multilingüe v1.1 (`ef_dora`, `em_alex`, `em_santa`), las dos por sherpa-onnx | sherpa-onnx corre los modelos de Piper sin su código GPL; cada voz tiene su licencia. Se elige escuchando |

## Decisión
- El turno de voz lo maneja **Pipecat** en `hp-node-01`, salvo que el prototipo de E0 muestre que `speech-to-speech` rinde mejor. El orquestador propio queda para los estados del robot y se entera del turno por MQTT.
- La Pi transmite el audio continuo del arreglo de micrófonos ([ADR-0010](0010-audio-de-la-cabeza.md)) y reproduce la respuesta; ya no corta frases.
- STT y TTS van por **sherpa-onnx**; el LLM, donde diga la medición (`LLM_BASE_URL`).
- La voz se arma **oración por oración** mientras el LLM sigue escribiendo.
- A los 0,3 s, el robot pone la expresión «pensando».
- STT y TTS se eligen midiendo alternativas. El código hecho hasta ahora queda fuera por el momento (decisión del 24 nov): no es una de las opciones de partida.

## Cómo se valida
1. **Prototipo de E0:** el mismo turno con Pipecat y con `speech-to-speech`, con un micrófono en `hp-node-01`. Se miden el tiempo hasta la primera palabra y si se deja interrumpir.
2. Meta: menos de 3 s desde que la persona calla hasta que el robot empieza a hablar, medidos en 20 turnos (**meta, no verificado**). Si en el Xeon no se cumple, el LLM pasa a norea-node. *18 dic 2026: regla reemplazada por el [ADR-0014](0014-conversacion-local.md).*

## Lo medido en el simulador (18 dic)
El [simulador](0013-simulador-en-el-navegador.md) armó este turno en `hp-node-01`, solo con CPU, con el micrófono y el parlante del navegador en lugar de los de la Pi. Lo que confirma y lo que ajusta:

| Paso | Qué quedó | Medido (voces sintéticas) |
|---|---|---|
| Motor del turno | Pipecat **1.19.0** (no 1.17): `PipelineTask` pasó a `PipelineWorker` | Corre en el Xeon sin errores de instrucciones |
| Fin de turno | Silero VAD + Smart Turn v3.2, con 1,5 s de silencio máximo cuando Smart Turn duda (Pipecat trae 3 s) | Con 3 s, un turno esperó los 3 s completos |
| STT | **Parakeet TDT 0.6B v3** por sherpa-onnx 2.0.4, como se esperaba | 11 % de palabras mal y 0,7 s por frase; Whisper small 6,6 s; Moonshine 32 % ([medición](../estado-del-arte/simulador-voz-y-vision.md#voz-a-texto-la-medición-18-dic)) |
| LLM | `qwen3:1.7b` en el Ollama del servidor, **sin «thinking»** (`reasoning_effort: none`) y precargado al encender y cada 4 min | Con «thinking», 80 tokens se gastan pensando y no dice nada. En frío, leer el prompt de sistema tomó 11 s |
| TTS | Piper `es_ES-davefx-medium` por `piper-tts` (GPL) dentro de la imagen del simulador, que no se distribuye; en el robot va por sherpa-onnx, como dice la decisión | 1 s de voz en 0,08 s |
| Turno completo | **Mediana 7,9 s** (5,7–8,7 s) en 9 turnos: la meta de 3 s no se cumple en esta CPU. Según la regla de este ADR, el LLM pasaba a norea-node; lo reemplaza el [ADR-0014](0014-conversacion-local.md) | Smart Turn esperó 1,5 s en 3 de 9 turnos; Parakeet 1,2–1,4 s; el LLM, 2,3–4,9 s hasta la primera palabra (crece con el historial) y 0,7–2,2 s hasta cerrar la primera oración; Piper 0,2–0,5 s |

## Antecedente: el código anterior (revisado el 24 nov, tarde)
Queda fuera del diseño; se deja solo como registro de lo que se probó. Leído sin ejecutarlo:
- **Cerebro** (`hp-node-01`, Flask en el puerto 5000). La cámara abre y cierra la sesión (`POST /presencia` con `llego` o `se_fue`); el texto de la persona entra por `POST /voz-texto`. Llama a Ollama en streaming con `qwen3:1.7b`, sin modo «thinking», y **manda la respuesta oración por oración** a la voz, como propone este ADR. Si la persona se va, corta la generación. Tras 25 s de silencio, ofrece un tema (dos veces como máximo). Recuerda los últimos 4 turnos.
- **Memoria:** busca por palabras clave en las notas `.md` de `memoria/` y pega hasta unos 3200 caracteres en el prompt. Solo lee: no escribe nada de lo conversado.
- **Cliente de voz** (pensado para `hp-voz-01`). Se graba apretando ENTER, sin VAD. La voz a texto (Whisper) y el texto a voz (Kokoro, 24 kHz) son servicios locales por TCP, y su código no está en `hp-node-01`.
- **Mandíbula:** desactivada en el código (`ORDENES_URL = ""`). La duración de cada frase se estima en 0,065 s por carácter.

Problemas encontrados (deducidos leyendo, **no verificados** corriendo):
1. El cliente manda el texto a `/preguntar`, pero ninguna versión del cerebro (v3 a v7) tiene esa ruta: usan `/voz-texto`. Con la v7, cada pregunta recibiría un 404.
2. La personalidad se busca en `serverinmoov/pers_feria.md`, pero el archivo es `memoria/perso_feria.md`. Nunca se carga, así que se usa la personalidad escrita en el código, y la nota entra a la búsqueda como si fuera memoria.
3. Las IPs de Tailscale están escritas a mano en los dos archivos ([ADR-0003](0003-mensajeria.md)).
4. El encabezado y `/salud` dicen «v6» en el archivo v7, y no hay git para saber qué cambió entre versiones.

Este código queda fuera por ahora (decisión del 24 nov): primero se cierra la arquitectura. La revisión queda solo como antecedente de lo que ya se probó.

Relacionado: [orquestador](../especificaciones/orquestador.md) · [índice](README.md)
