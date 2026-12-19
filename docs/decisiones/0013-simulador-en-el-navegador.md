---
title: "ADR-0013: simular la cabeza completa desde el navegador"
date: 2026-12-18
estado: propuesta
tags: [adr, simulacion, voz, vision, navegador]
---
# ADR-0013: simular la cabeza completa desde el navegador

- **Estado:** propuesta
- **Propone:** Camilo (18 dic 2026)
- **Validado por:** —
- **Evidencia:** prueba de punta a punta en `hp-node-01` el 18 dic 2026 ([bitácora](../bitacora/2026-12-18-simulador.md)) y [estado del arte del simulador](../estado-del-arte/simulador-voz-y-vision.md). Restricciones de ese día: solo `hp-node-01`; el segundo servidor está en mantención y la GPU de norea-node está ocupada.

## Contexto
El [gemelo](0012-gemelo-digital-de-la-cara.md) mueve la cara, pero nada lo alimenta como en la cabeza real: faltan los ojos (cámara), los oídos (micrófono) y la voz (parlante). La cámara de la Pi y el arreglo de micrófonos ([ADR-0010](0010-audio-de-la-cabeza.md)) todavía no están. Cualquier computador del lab tiene cámara, micrófono y parlante, y el navegador los presta con permiso de quien lo usa. El servidor no tiene GPU útil y su Xeon E5-1607 no tiene AVX2.

## Opciones
**Cómo viajan el audio y la imagen**

| Opción | A favor | En contra |
|---|---|---|
| A. WebRTC (SmallWebRTC de Pipecat, con aiortc) | Es lo estándar en agentes de voz; el navegador cancela el eco sobre el audio remoto; poca latencia | Necesita UDP e ICE, que no pasan por un túnel SSH; el extra `webrtc` de Pipecat fija OpenCV < 5, que choca con YuNet 2026may |
| **B. WebSocket: audio PCM y cuadros JPEG** | Pasa por el túnel SSH y por `tailscale serve`; es lo que hará la Pi (audio continuo por WebSocket, [ADR-0007](0007-voz-y-conversacion.md)); sin dependencias nuevas | Sin cancelación de eco propia: hay que hablar por turnos (half-duplex); 10 cuadros JPEG por segundo pesan más que un video comprimido |
| C. Todo dentro del navegador (modelos en WebGPU o wasm) | No usa el servidor | No prueba el *backend* que irá en el robot y depende del computador de cada uno |

**Cómo se entra a la página** (el navegador solo presta cámara y micrófono en `https://` o en `localhost`)

| Opción | A favor | En contra |
|---|---|---|
| **Túnel SSH a `localhost` (hoy)** | No cambia nada en la red | Cada persona necesita cuenta SSH en el servidor |
| HTTPS con `tailscale serve` | Cualquiera de la red del lab entra con un enlace | Hay que activar HTTPS en la cuenta de Tailscale y el nombre de la máquina queda público en los registros de certificados (*Certificate Transparency*): **requiere el OK de Camilo** |
| Bandera de Chrome por persona | No cambia el servidor | Cada uno configura su Chrome; Firefox no la tiene |

## Decisión propuesta
1. **Opción B, por turnos (half-duplex)**, como la cabeza sin el arreglo XVF3800 ([ADR-0010](0010-audio-de-la-cabeza.md)): mientras el robot habla, el navegador manda silencio.
2. **El programa del borde corre en el servidor con el mismo código** (`python -m inmoov_borde.sim`): la cámara se cambia por cuadros del navegador y la salida es la del gemelo. Lo que se prueba aquí es lo que irá a la Pi ([ADR-0011](0011-la-mirada-se-cierra-en-la-pi.md)).
3. **La voz con Pipecat 1.19.0 en un servicio aparte:** Silero VAD y Smart Turn v3.2 deciden el turno; la voz a texto es **Parakeet TDT 0.6B v3** (int8, con sherpa-onnx), que en la medición del 18 dic se equivocó en el 11 % de las palabras, contra 19 % de Whisper small y 32 % de Moonshine ([estado del arte](../estado-del-arte/simulador-voz-y-vision.md#voz-a-texto-la-medición-18-dic)); Moonshine queda como alternativa con `STT_MOTOR=moonshine`; el LLM va por la API estándar en `LLM_BASE_URL` (hoy `qwen3:1.7b` en el Ollama del servidor, sin «thinking»); Piper habla con la voz `es_ES-davefx-medium`.
4. **Solo `hp-node-01`.** La GPU de norea-node (GTX 1060) queda como opción: se cambia `LLM_BASE_URL` sin tocar el código. El segundo servidor no entra hasta su mantención.
5. **Una sola puerta** (Caddy) en `127.0.0.1:8092`: la página, `/ws/vision`, `/ws/voz`, el visor (`/visor/`) y su puente (`/puente`) salen del mismo origen. Hoy se entra por túnel SSH; HTTPS queda pendiente del OK de Camilo.
6. **Quién publica `inmoov/estado`:** el borde publica `reposo` y `atencion` (la cara, ADR-0011) y la voz publica `escuchando`, `pensando` y `hablando`, y vuelve a `atencion` al terminar de hablar.
7. **La boca sigue a la voz que suena:** el navegador mide el volumen antes de un retardo de 100 ms y lo manda al borde; así la mandíbula del gemelo parte antes que el sonido, porque un atraso de la boca se nota antes que un adelanto (ITU-R BT.1359).

```mermaid
flowchart LR
  subgraph N["Navegador (cualquier computador)"]
    C["Cámara"] --> J["JPEG 320×240, ≤ 10/s"]
    MI["Micrófono"] --> W["microfono.js: 16 kHz, bloques de 20 ms<br/>(silencio mientras el robot habla)"]
    R["Voz del robot, 24 kHz"] --> E["Volumen → boca"] --> D["Retardo 100 ms"] --> PA["Parlante"]
  end
  subgraph S["hp-node-01 · Caddy en 127.0.0.1:8092"]
    B["borde (sim.py):<br/>YuNet → seguimiento → atención → mirada → mezclador"]
    V["voz (Pipecat): VAD + Smart Turn → STT → LLM → Piper"]
    O["Ollama :11434"]
    G["gemelo: MQTT → ROS 2 → visor"]
  end
  J -- "/ws/vision" --> B
  E -- "/ws/vision {boca}" --> B
  W -- "/ws/voz" --> V
  V -- "/ws/voz" --> R
  V <--> O
  B -- "inmoov/servos/pose" --> G
  V -- "inmoov/estado, inmoov/expresion" --> G
```

## Licencias
| Pieza | Licencia | Qué implica |
|---|---|---|
| YuNet 2026may (OpenCV Zoo) | MIT | Libre |
| Pipecat 1.19.0, Smart Turn v3.2 | BSD-2-Clause | Libre |
| Silero VAD (dentro de Pipecat) | MIT | Libre |
| Parakeet TDT 0.6B v3 (NVIDIA), por defecto | CC-BY-4.0 | Libre, nombrando a NVIDIA y la licencia: la página lo hace |
| sherpa-onnx 2.0.4 | Apache-2.0 | Libre |
| Modelos de Moonshine en español (solo con `STT_MOTOR=moonshine`) | Moonshine AI Community License (15 jun 2025); el código `moonshine-voice` es MIT | Gratis para investigación y uso no comercial; para distribuir pide copia de la licencia, un aviso y «Powered by Moonshine AI». Viene apagado |
| Motor `piper-tts` 1.9.2 | GPL-3.0-or-later | Solo dentro de la imagen del servidor, que no se distribuye. Para distribuir el robot, la misma voz corre con sherpa-onnx (Apache-2.0) sin código GPL |
| Voz `es_ES-davefx-medium` | Datos CC0 (ficha del modelo) | Libre |
| `qwen3:1.7b` | Apache-2.0 | Libre |
| Caddy 2.11.9 | Apache-2.0 | Libre |

## Cómo se valida
1. **Ojos:** con una cara a menos de 1,5 m, el robot pasa a `atencion` y el gemelo gira hacia ella. Hecho el 18 dic con una foto como cámara (bitácora).
2. **Turno de voz:** 20 turnos con 3 personas reales; la mediana desde que la persona calla hasta que el robot empieza a hablar es menor que 3 s ([RNF-05](../requisitos.md), meta del ADR-0007). **Con voces sintéticas (18 dic): mediana 7,9 s en 9 turnos, no se cumple en la CPU del servidor** (desglose en la [bitácora](../bitacora/2026-12-18-simulador.md)); se vuelve a medir con la GPU de norea-node. Falta la prueba con personas.
3. **Boca:** la mandíbula se mueve mientras suena la voz del robot y se cierra en silencio. Hecho el 18 dic: salió de reposo solo mientras hablaba el robot (de 90° a 135°).
4. **Servidor:** con una conversación en curso, el servidor no pasa de 3 de sus 4 núcleos en promedio, para dejar aire al LLM. Medido el 18 dic: 2,4 núcleos en promedio, con el 100 % mientras el LLM responde.

## Consecuencias
- E2-2 (seguir la cara) y E3-2 a E3-5 (voz a texto, turno completo, voz y boca) se pueden avanzar sin la Pi ni el arreglo de micrófonos; la validación final sigue siendo en la cabeza real.
- Los temas `inmoov/voz/*` e `inmoov/audio/vad` del [contrato MQTT](../especificaciones/contrato-mqtt.md) quedan reemplazados por el WebSocket de la voz, como anticipaba el ADR-0007.
- Entran un programa GPL (Piper) y un modelo de licencia comunitaria (ver tabla). Antes de distribuir una imagen o el robot, se revisa esta tabla.
- Pipecat cambia rápido (de la 1.17 a la 1.19 en un mes, con clases que pasan a obsoletas): las versiones quedan fijas en la imagen.
- Con solo la CPU del servidor, el robot tarda unos 8 s en responder y `qwen3:1.7b` a veces repite la pregunta o pone emojis aunque el prompt lo prohíba; un filtro fijo entre el LLM y la voz (`voz/limpieza.py`) los quita. Sirve para probar la cadena completa, no para medir la experiencia final: eso se mide con la GPU de norea-node. *18 dic 2026: la GPU pasa a ser opcional ([ADR-0014](0014-conversacion-local.md)).*
- Sin autenticación: cualquiera que llegue a la página controla la mirada y habla con el robot. Por eso escucha solo en `127.0.0.1`.

Relacionado: [simulador](../../servidor/simulador/README.md) · [especificación](../especificaciones/simulador.md) · [ADR-0007](0007-voz-y-conversacion.md) · [ADR-0012](0012-gemelo-digital-de-la-cara.md) · [índice de decisiones](README.md)
