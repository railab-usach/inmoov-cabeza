---
title: Configuración (variables)
date: 2026-11-24
tags: [especificacion, configuracion]
---
# Configuración (variables)

Cada equipo tiene un archivo `.env`, que **no** se sube a git; en el repo va `.env.ejemplo`. Al arrancar, cada módulo valida sus variables con pydantic: si falta una o tiene el tipo equivocado, se detiene y dice cuál. Aquí no van claves; si algún día hay una, se guarda en el `.env` del equipo y nunca en el chat.

## Comunes
| Variable | Tipo | Por defecto | Qué controla |
|---|---|---|---|
| `MQTT_HOST` | texto | `hp-node-01` | Nombre del broker (MagicDNS), nunca una IP |
| `MQTT_PORT` | entero | `1883` | Puerto del broker |
| `LOG_LEVEL` | texto | `INFO` | Cuánto detalle se registra: `DEBUG`, `INFO`, `WARNING` |

## Pi (`borde/`)
| Variable | Tipo | Por defecto | Unidad | Qué controla |
|---|---|---|---|---|
| `CAM_DEVICE` | texto | `/dev/video0` | — | Cámara USB |
| `CAM_ANCHO`, `CAM_ALTO` | entero | `320`, `240` | px | Resolución para detectar |
| `CAM_FPS` | entero | `15` | cuadros/s | Cuadros que se piden a la cámara |
| `DET_UMBRAL` | decimal | `0.8` | 0–1 | Confianza mínima de YuNet |
| `SERIAL_PUERTO` | texto | `/dev/ttyACM0` | — | Arduino |
| `SERIAL_BAUDIOS` | entero | `115200` | baudios | Velocidad del enlace serial |
| `AUDIO_TASA` | entero | `16000` | Hz | Muestreo del micrófono |
| `VAD_SILENCIO_MS` | entero | `600` | ms | Silencio que marca el fin de una frase |
| `BOCA_VENTANA_MS` | entero | `30` | ms | Ventana de la envolvente de la mandíbula |
| `ORQ_URL` | texto | `http://hp-node-01:8080` | — | Adónde se suben las frases |

## Orquestador (`servidor/`)
| Variable | Tipo | Por defecto | Unidad | Qué controla |
|---|---|---|---|---|
| `LLM_BASE_URL` | texto | `http://localhost:11434/v1` | — | Quién responde: Ollama del Xeon o de norea-node |
| `LLM_MODEL` | texto | (sale de E0) | — | Nombre del modelo en Ollama |
| `LLM_API_KEY` | texto | `ollama` | — | Ollama la ignora, pero el cliente estándar la exige |
| `LLM_MAX_TOKENS` | entero | `120` | tokens | Largo máximo de una respuesta hablada |
| `LLM_TIMEOUT_S` | decimal | `8` | s | Tiempo antes de usar la frase de respaldo |
| `STT_URL` | texto | `http://localhost:8081` | — | Servicio de voz a texto |
| `TTS_VOZ` | texto | `es_MX-claude-high` | — | Voz de Piper (**no verificada**: se elige escuchando) |
| `DIST_ATENCION_M` | decimal | `1.5` | m | Distancia a la que el robot «se fija» en alguien |
| `T_SIN_CARAS_S` | decimal | `10` | s | Sin caras durante este tiempo, vuelve al reposo |
| `T_PENSANDO_S` | decimal | `0.3` | s | Espera antes de poner la cara de «pensando» |
| `HISTORIAL_TURNOS` | entero | `6` | turnos | Cuántos turnos previos ve el LLM |

Relacionado: [ADR-0009](../decisiones/0009-estructura-del-codigo.md) · Up: [especificaciones](README.md)
