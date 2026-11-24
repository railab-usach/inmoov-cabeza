---
title: "ADR-0002: sistema operativo de la Raspberry Pi"
date: 2026-11-24
estado: propuesta
tags: [adr, pi, so]
---
# ADR-0002: sistema operativo de la Raspberry Pi

- **Estado:** propuesta
- **Propone:** Camilo (auditoría del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** foto del 18 nov: la Pi arranca un kernel `6.12.56-1+rpt1` en `aarch64` (Raspberry Pi OS de 64 bits, instalado por Emilio). No se sabe si es la versión Lite o la de escritorio (**no verificado**).

## Contexto
La Pi 3B tiene 1 GB de RAM y 4 núcleos Cortex-A53. Va a capturar video y audio y a mandar órdenes al Arduino. La versión de octubre de 2026 de Raspberry Pi OS (Debian 13 «Trixie») sigue soportando la Pi 3B, en 64 y en 32 bits.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| Pi OS Lite, 64 bits | Sin escritorio, ahorra RAM; hay ruedas listas de OpenCV, numpy y onnxruntime para `aarch64` | Las direcciones de 64 bits gastan un poco más de RAM que en 32 |
| Pi OS de escritorio | Sirve para depurar con monitor | El escritorio se come 200–300 MB de 1 GB (**no verificado**) |
| Pi OS de 32 bits | Gasta menos RAM | Menos ruedas listas; varias librerías hay que compilarlas |
| Ubuntu Server para Pi | El mismo sistema que el servidor; ROS 2 | Más pesado; ROS 2 en 1 GB queda justo |

## Decisión
**Raspberry Pi OS Lite de 64 bits (Trixie)**, sin escritorio y sin ROS 2 en la Pi. Si alguna vez se usa ROS 2, corre en el servidor, con un puente desde MQTT.

## Cómo se valida
Diez minutos después de arrancar, con los servicios del robot detenidos, `free -m` debe mostrar más de 700 MB libres (**meta, no verificado**). Si la instalación actual trae escritorio, se reinstala la Lite y se anota en la bitácora.

Relacionado: [ADR-0004](0004-vision.md) · [índice](README.md)
