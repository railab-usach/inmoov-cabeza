---
title: Bitácora del robot
date: 2026-11-24
tags: [indice, bitacora]
---
# Bitácora del robot

Una entrada por jornada de trabajo: qué se hizo, qué se midió y qué quedó pendiente. Nombre del archivo: `AAAA-MM-DD-tema.md`. Las mediciones van con el comando que las produjo, para que otra persona pueda repetirlas.

| Fecha | Entrada |
|---|---|
| 2026-11-24 | Repo creado con la auditoría de lo hecho; ver [decisiones](../decisiones/README.md) |
| 2026-11-24 | El código hecho hasta el 21 nov queda fuera por ahora. [Revisión de arquitectura](../revision-arquitectura.md): Pipecat para el turno de voz, sherpa-onnx para el audio, ServoEasing para los servos y el [ADR-0010](../decisiones/0010-audio-de-la-cabeza.md) del arreglo de micrófonos |
| 2026-12-17 | [Gemelo digital de la cara en hp-node-01](2026-12-17-gemelo.md): Docker, 4 contenedores, ~5 % de CPU |
| 2026-12-18 | [Mezclador de animación en reposo (E1-4)](2026-12-18-mezclador.md): 13 parpadeos irregulares en 60 s en el gemelo; ~1 % de un núcleo |
| 2026-12-18 | [Simulador en el navegador](2026-12-18-simulador.md): la cámara, el micrófono y el parlante del navegador mueven el gemelo y conversan con el robot; turno de voz de 7,9 s (mediana) solo con la CPU del servidor |

Up: [documentación](../README.md)
