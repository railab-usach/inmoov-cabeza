---
title: "ADR-0005: cómo viaja el video"
date: 2026-11-24
estado: propuesta
tags: [adr, video, red]
---
# ADR-0005: cómo viaja el video

- **Estado:** propuesta
- **Propone:** Camilo (auditoría del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** foto del 18 nov: un navegador abre `http://<pi>:8080/video_feed` (Flask con MJPEG, hecho por Emilio). La cámara es una webcam USB de 480p, o 720p como máximo (Camilo, 16 nov). Sus formatos nativos están **no verificados**.

## Contexto
MJPEG significa enviar una foto JPEG por cuadro. Si la cámara ya entrega MJPEG, la Pi solo reenvía los bytes. Si entrega video crudo (YUYV), la Pi tiene que comprimir cada cuadro en software, y en una Pi 3B eso gasta mucha CPU (**no verificado** cuánta). La Pi 3B tiene Ethernet de 100 Mbps y comparte el bus USB 2.0 entre la red y la cámara.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| Flask con MJPEG recomprimido (hoy) | Ya funciona; se ve en cualquier navegador | Si la cámara no entrega MJPEG, recomprimir gasta CPU; 5–10 Mbps a 640×480 (**no verificado**) |
| MJPEG directo de la cámara, sin recomprimir | Casi cero CPU en la Pi | Solo si la cámara lo entrega de forma nativa |
| H.264 por hardware + RTSP (MediaMTX 1.21.4) | 1–2 Mbps; buen camino para el panel con WebRTC | Más piezas; más difícil para quien recién llega |
| No enviar video: todo en la Pi y solo eventos | Lo más liviano para la red | No sirve para reconocer caras ni para el panel |

## Decisión
- El lazo de la mirada **no depende del video**: la detección corre en la Pi ([ADR-0004](0004-vision.md)).
- Al servidor va un video de baja frecuencia (5 cuadros por segundo) para reconocer caras y mostrar el panel.
- Ese video viaja como **MJPEG directo de la cámara**, si la cámara lo entrega. Si no, se usa H.264 por hardware.
- Flask se mantiene para el panel de depuración de la Pi.

## Cómo se valida
1. `v4l2-ctl -d /dev/video0 --list-formats-ext` dice si la cámara entrega MJPEG y en qué resoluciones.
2. `top` en la Pi, con el stream abierto, muestra cuánta CPU gasta en cada caso.

Relacionado: [ADR-0004](0004-vision.md) · [índice](README.md)
