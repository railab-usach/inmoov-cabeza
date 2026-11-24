---
title: "ADR-0009: estructura del código y herramientas"
date: 2026-11-24
estado: propuesta
tags: [adr, codigo, python, ci]
---
# ADR-0009: estructura del código y herramientas

- **Estado:** propuesta
- **Propone:** Camilo (auditoría del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** el equipo coincidió el 23 nov en que lo armado funciona, pero sus conexiones son frágiles y conviene rehacerlas paso a paso y documentadas. Las IPs están escritas en el código (foto del 16 nov). No hay repo con código.

## Contexto
El código vive en cada equipo, sin git ni versiones fijas. Cuando alguien egrese, se pierde. Quien llega no sabe qué instalar ni en qué versión.

## Decisión
- **Un repo para el robot**, con esta estructura:
  - `firmware/`: Arduino.
  - `borde/`: Pi.
  - `servidor/`: orquestador, voz y visión.
  - `config/`: `servos.yaml` y ejemplos de `.env`.
  - `herramientas/`: mediciones e inventarios.
  - `docs/`: el vault.
- **Python 3.12 o superior**, con `uv` 0.13.9: cada parte tiene su `pyproject.toml` y su `uv.lock`, que fija las versiones exactas. Se instala con `uv sync`.
- **Configuración fuera del código:** un `.env` por equipo (que no se sube a git; se sube un `.env.ejemplo`), validado con pydantic 2.14.4 al arrancar. Si falta una variable, el programa se detiene con un mensaje claro.
- **Calidad:** `ruff` 0.17.6 para estilo y `pytest` 9.2.0 para pruebas. GitHub Actions las corre en cada *push*, gratis porque el repo es público.
- **Registros** con `logging` (nada de `print`), en el nivel que diga `LOG_LEVEL`.
- **El código hecho hasta el 21 nov queda fuera del repo por ahora** (decisión del 24 nov): primero se cierra la arquitectura y después se escribe el código nuevo según las especificaciones.

## Opciones descartadas
- *pip + requirements.txt*: no fija las dependencias de las dependencias, así que la instalación cambia según el día.
- *conda*: pesado para la Pi.
- *Docker en la Pi*: gasta RAM de 1 GB sin aportar a este caso.

Relacionado: [versiones](../especificaciones/versiones.md) · [configuración](../especificaciones/configuracion.md) · [índice](README.md)
