---
title: Decisiones del robot (ADR)
date: 2026-11-24
tags: [indice, adr]
---
# Decisiones del robot (ADR)

Cada decisión de arquitectura queda en un archivo numerado. La regla: **nada se mantiene porque ya estaba hecho**. Lo que existe también pasa por un ADR para validarlo. Un ADR pasa de «propuesta» a «aceptada» en una reunión, anotando quiénes estuvieron y la fecha. Las decisiones de la infraestructura (sistema del servidor, red, LLM) están en [railab-servidor](https://github.com/railab-usach/railab-servidor/tree/main/docs/decisiones).

| ADR | Qué se propone | Revisa lo hecho | Estado |
|---|---|---|---|
| [0001](0001-objetivo-y-principios.md) | Humanizar primero sin IA; los lazos rápidos no cruzan la red | — | propuesta |
| [0002](0002-so-de-la-pi.md) | Pi OS Lite de 64 bits, sin escritorio | Pi OS de 64 bits de Emilio | propuesta |
| [0003](0003-mensajeria.md) | MQTT para eventos; HTTP solo para el audio; nada de IPs en el código | HTTP POST a una IP fija | propuesta |
| [0004](0004-vision.md) | YuNet en la Pi y SFace en el servidor | Detección por color | propuesta |
| [0005](0005-video.md) | La mirada no depende del video; MJPEG directo de la cámara si es posible | Flask con MJPEG | propuesta |
| [0006](0006-control-de-servos.md) | El Arduino mueve los dos PCA9685; la Pi manda poses | MyRobotLab y arquitectura v2 | propuesta |
| [0007](0007-voz-y-conversacion.md) | Pipecat para el turno de voz; STT y TTS por sherpa-onnx, elegidos midiendo | Voz en un notebook | propuesta |
| [0008](0008-identidad-y-privacidad.md) | Solo integrantes con consentimiento; visitantes sin biométricos | QR y símbolos | propuesta |
| [0009](0009-estructura-del-codigo.md) | Monorepo, `uv`, configuración validada, CI | Scripts sueltos | propuesta |
| [0010](0010-audio-de-la-cabeza.md) | Arreglo de micrófonos con cancelación de eco y dirección de la voz | — (faltaba) | propuesta |
| [0011](0011-la-mirada-se-cierra-en-la-pi.md) | La Pi cierra los lazos rápidos (mirada, parpadeo, atención); el servidor, siempre encendido y por Tailscale, maneja la conversación y la memoria | El orquestador en el servidor | propuesta |
| [0012](0012-gemelo-digital-de-la-cara.md) | Gemelo cinemático de la cara (URDF desde `servos.yaml`, ROS 2 solo en el servidor, visor en el navegador) para avanzar H3 y H4 sin el robot; Gazebo no | — (nuevo) | propuesta |
| [0013](0013-simulador-en-el-navegador.md) | Simular la cabeza completa desde el navegador: la cámara, el micrófono y el parlante de cualquier computador, con el borde y la voz en `hp-node-01` por WebSocket | — (nuevo) | propuesta |
| [0014](0014-conversacion-local.md) | La conversación corre completa en el servidor 1, con respuestas escritas primero; la GPU de norea es opcional | El modelo en la GPU de norea (ADR-0007) | propuesta |

La [revisión de arquitectura](../revision-arquitectura.md) del 24 nov compara cada decisión con las alternativas vigentes y explica qué se cambió.

## Cómo proponer una decisión
1. Copia la [plantilla](0000-plantilla.md) con el número siguiente.
2. Escribe las opciones con lo que pesa a favor y en contra de cada una, y cómo se valida.
3. Ábrelo como *pull request* o tráelo a la reunión. Si se acepta, cambia el estado y anota quiénes lo validaron.

Up: [documentación](../README.md)
