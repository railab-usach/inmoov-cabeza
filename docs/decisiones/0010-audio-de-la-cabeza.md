---
title: "ADR-0010: micrófono, eco y dirección de la voz"
date: 2026-11-24
estado: propuesta
tags: [adr, audio, hardware]
---
# ADR-0010: micrófono, eco y dirección de la voz

- **Estado:** propuesta
- **Propone:** Camilo ([revisión de arquitectura](../revision-arquitectura.md) del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** [wiki del ReSpeaker XVF3800](https://wiki.seeedstudio.com/respeaker_xvf3800_introduction/) (cancelación de eco, *beamforming*, dirección de llegada, supresión de ruido, VAD; funciona con Raspberry Pi OS por USB); trabajos sobre Furhat, que usa la dirección de llegada para conversar con varias personas ([arXiv 2503.15496](https://arxiv.org/html/2503.15496v2)); [hardware](../hardware/README.md), donde el ventilador de la Pi queda cerca del micrófono.

## Contexto
Ningún ADR decidía cómo oye el robot. Un robot que conversa habla y escucha al mismo tiempo, y eso trae tres problemas:
1. **Eco.** El micrófono capta la voz del propio robot. Sin cancelarla, el robot se interrumpe solo o transcribe lo que él mismo dijo, y nadie puede interrumpirlo.
2. **Ruido.** El ventilador de la Pi, los servos y, en una feria, la gente alrededor.
3. **De dónde viene la voz.** Con varias personas al frente, la cámara ve caras, pero no sabe cuál habla. Si alguien habla fuera de cámara, el robot no sabe hacia dónde girar.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| Micrófono USB simple | Barato; ya hay | No resuelve ninguno de los tres problemas |
| Micrófono simple + cancelación de eco por software en la Pi (WebRTC APM, speexdsp) | No hay que comprar nada | Gasta CPU de la Pi 3B, que ya va cargada; exige que la reproducción y la captura estén sincronizadas; que alcance está **no verificado** |
| **Arreglo de micrófonos con DSP por USB** (ReSpeaker XVF3800, 4 micrófonos) | El chip hace la cancelación de eco, el ruido, la dirección de llegada y el VAD; no gasta CPU de la Pi; capta hasta unos 5 m según el fabricante | Hay que comprarlo (precio en Chile **no verificado**). Para cancelar el eco, el chip necesita conocer el audio que sale: el parlante tiene que ir conectado al mismo arreglo (**no verificado** en este modelo) |
| Arreglo de la generación anterior (XVF3000) | Más ejemplos para la Pi; quizá más barato (**no verificado**) | Chip más antiguo |
| Sin hardware: no escuchar mientras habla (*half-duplex*) | Cero costo | No se lo puede interrumpir; se siente menos humano |

## Decisión
- **Un arreglo de micrófonos con DSP por USB**, conectado a la Pi, con el parlante en la salida del mismo arreglo. La primera candidata es la XVF3800; si no se consigue, la XVF3000.
- La Pi publica la dirección de llegada mientras alguien habla. El tema MQTT se agrega al [contrato](../especificaciones/contrato-mqtt.md) cuando se acepte este ADR.
- El arreglo va lejos del ventilador de la Pi.
- **Mientras no se compre**, el robot funciona en *half-duplex* con el micrófono USB: no escucha mientras habla. Ese es también su modo degradado.

## Cómo se valida
Metas (**no verificadas**) medidas a 1 m, con el robot hablando:
1. Alguien lo interrumpe con voz normal y el turno se corta en menos de 0,5 s, en 9 de 10 intentos.
2. Si nadie más habla, la transcripción queda vacía en 10 de 10 intentos: el robot no se transcribe a sí mismo.
3. La dirección de llegada se equivoca en menos de 20° para una persona a 1 m.

## Consecuencias
- Es una compra para el lab o para Camilo.
- El reto E3-1 cambia: la Pi ya no corta frases; transmite el audio limpio del arreglo ([revisión de arquitectura](../revision-arquitectura.md)).
- La mirada puede girar hacia quien habla aunque esté fuera de cámara (etapa E2).

Relacionado: [ADR-0007](0007-voz-y-conversacion.md) · [hardware](../hardware/README.md) · [índice](README.md)
