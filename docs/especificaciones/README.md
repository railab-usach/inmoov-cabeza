---
title: Especificaciones
date: 2026-11-24
tags: [indice, especificacion]
---
# Especificaciones

El diseño completo del robot, a nivel de pseudocódigo: cada módulo con sus entradas, salidas, librerías, versiones, variables y lógica. Se escriben **después** de que el ADR correspondiente queda aceptado y **antes** del código.

## Lo común (las fronteras)
- [Contrato MQTT](contrato-mqtt.md): temas y formato de cada mensaje.
- [Configuración](configuracion.md): todas las variables, con tipo, valor por defecto y unidad.
- [Versiones fijadas](versiones.md): sistemas, librerías y modelos.
- [Plantilla de módulo](plantilla-modulo.md): úsala para escribir una especificación nueva.

## Módulos
| Módulo | Corre en | Etapa | ADR | Estado |
|---|---|---|---|---|
| Firmware de servos (interpolación, límites, watchdog, protocolo serial) | Arduino Uno | E1 | 0006 | por escribir |
| [Animación en reposo](animacion-en-reposo.md) (parpadeo, sacadas, respiración, mezcla de capas); expresiones en E1-5 | Pi | E1 | 0009, 0011, 0012 | borrador: implementada y probada en el gemelo (falta salida `serial`) |
| Visión (YuNet, seguimiento, distancia) | Pi | E2 | 0004, 0005 | por escribir (el código ya corre en el [simulador](simulador.md)) |
| Mirada (ojos rápidos, cuello lento, convergencia) | Pi | E2 | 0006 | por escribir (ojos y cuello ya corren en el [simulador](simulador.md); falta la convergencia) |
| Audio (micrófono, VAD, subir frases, reproducir, boca) | Pi | E3 | 0007 | por escribir |
| [Orquestador](orquestador.md) | `hp-node-01` | E2–E3 | 0003, 0007 | borrador (ejemplo) |
| [Simulador en el navegador](simulador.md) (ojos, oídos y voz por WebSocket) | `hp-node-01` + navegador | E2–E3 | 0007, 0011, 0012, 0013 | borrador: probado de punta a punta con voces sintéticas |
| Voz a texto (servicio STT) | `hp-node-01` | E3 | 0007 | por escribir (Parakeet v3 ya corre en el [simulador](simulador.md)) |
| Texto a voz (servicio TTS) | `hp-node-01` | E3 | 0007 | por escribir (Piper ya corre en el [simulador](simulador.md)) |
| Identidad (SFace, enrolamiento, consentimiento) | `hp-node-01` | E4 | 0004, 0008 | por escribir |
| Memoria (fichas por persona) | `hp-node-01` | E4 | 0008 | por escribir |
| Panel web (estado, video, calibración) | `hp-node-01` | E1–E4 | — | por escribir |

Escribir una especificación también es un reto: ver [etapas](../etapas.md).

Up: [documentación](../README.md)
