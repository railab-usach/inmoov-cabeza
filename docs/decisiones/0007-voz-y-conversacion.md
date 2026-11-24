---
title: "ADR-0007: voz y conversación"
date: 2026-11-24
estado: propuesta
tags: [adr, voz, llm, stt, tts]
---
# ADR-0007: voz y conversación

- **Estado:** propuesta. El código del cerebro se revisó el 24 nov; faltan los servicios de voz a texto y de texto a voz, que corren en `hp-voz-01` (estaba apagado).
- **Propone:** Camilo (auditoría del 24 nov 2026)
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
| `hp-node-01` en CPU | Es del lab y está 24/7 | Sin AVX2: el LLM y el STT van lentos (**no verificado** cuánto) |
| norea-node (GTX 1060), compartido por Tailscale | Rápido; sirve aunque siga en la casa de Camilo (unos 0,2–0,4 s extra por turno) | Depende de un equipo personal |

## Opciones de librerías
| Paso | Candidatas (versión al 24 nov) | Nota |
|---|---|---|
| VAD | silero-vad 6.3 (con onnxruntime 1.32.0) | Corre en la Pi; corta la frase al final |
| STT | whisper.cpp 1.9.6 (vía pywhispercpp 1.5.1) · faster-whisper 1.2.1 | Gana la que mejor rinda en el Xeon sin AVX2 |
| LLM | Ollama con la API estándar ([ADR-0004 del servidor](https://github.com/railab-usach/railab-servidor/blob/main/docs/decisiones/0004-servidor-llm.md)) | El modelo se elige midiendo |
| TTS | Kokoro, el que ya usa el cliente de voz (versión **no verificada**) · Piper 1.8.0 (GPL-3.0) | Corre como proceso aparte, así su licencia no alcanza a nuestro código MIT; voz es_MX o es_ES, elegida escuchando |

## Decisión
- Los servicios van en `hp-node-01`, y el LLM, donde diga la medición (`LLM_BASE_URL`).
- La voz se arma **oración por oración** mientras el LLM sigue escribiendo.
- A los 0,3 s, el robot pone la expresión «pensando».
- Antes de elegir STT y TTS se mide; el código de Balter se sube a git tal como está y se compara con estas opciones.

## Cómo se valida
Meta: menos de 3 s desde que la persona calla hasta que el robot empieza a hablar, medidos en 20 turnos (**meta, no verificado**). Si en el Xeon no se cumple, el LLM pasa a norea-node.

## Revisión del código (24 nov, tarde)
Lo que hay hoy, leído sin ejecutarlo:
- **Cerebro** (`hp-node-01`, Flask en el puerto 5000). La cámara abre y cierra la sesión (`POST /presencia` con `llego` o `se_fue`); el texto de la persona entra por `POST /voz-texto`. Llama a Ollama en streaming con `qwen3:1.7b`, sin modo «thinking», y **manda la respuesta oración por oración** a la voz, como propone este ADR. Si la persona se va, corta la generación. Tras 25 s de silencio, ofrece un tema (dos veces como máximo). Recuerda los últimos 4 turnos.
- **Memoria:** busca por palabras clave en las notas `.md` de `memoria/` y pega hasta unos 3200 caracteres en el prompt. Solo lee: no escribe nada de lo conversado.
- **Cliente de voz** (pensado para `hp-voz-01`). Se graba apretando ENTER, sin VAD. La voz a texto (Whisper) y el texto a voz (Kokoro, 24 kHz) son servicios locales por TCP, y su código no está en `hp-node-01`.
- **Mandíbula:** desactivada en el código (`ORDENES_URL = ""`). La duración de cada frase se estima en 0,065 s por carácter.

Problemas encontrados (deducidos leyendo, **no verificados** corriendo):
1. El cliente manda el texto a `/preguntar`, pero ninguna versión del cerebro (v3 a v7) tiene esa ruta: usan `/voz-texto`. Con la v7, cada pregunta recibiría un 404.
2. La personalidad se busca en `serverinmoov/pers_feria.md`, pero el archivo es `memoria/perso_feria.md`. Nunca se carga, así que se usa la personalidad escrita en el código, y la nota entra a la búsqueda como si fuera memoria.
3. Las IPs de Tailscale están escritas a mano en los dos archivos ([ADR-0003](0003-mensajeria.md)).
4. El encabezado y `/salud` dicen «v6» en el archivo v7, y no hay git para saber qué cambió entre versiones.

Qué se propone rescatar: el corte por oraciones, la sesión abierta por presencia con cancelación y los empujones por silencio. Pasan al [orquestador](../especificaciones/orquestador.md), con MQTT en vez de HTTP para los eventos.

Relacionado: [orquestador](../especificaciones/orquestador.md) · [índice](README.md)
