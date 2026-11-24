---
title: Versiones fijadas
date: 2026-11-24
tags: [especificacion, versiones]
---
# Versiones fijadas

Verificadas el **24 nov 2026** en PyPI y en las páginas de versiones de GitHub, y ampliadas ese día con la [revisión de arquitectura](../revision-arquitectura.md). Se cambian en bloque: se edita esta tabla, se corre `uv lock` y se anota en la [bitácora](../bitacora/README.md). El archivo `uv.lock` de cada parte manda; esta tabla es para leer.

## Sistemas
| Equipo | Sistema | Python |
|---|---|---|
| Pi 3B | Raspberry Pi OS Lite de 64 bits (Trixie, versión del 6 oct 2026) | 3.13 (**no verificado** en la Pi) |
| `hp-node-01` | Ubuntu 26.04.1 LTS (verificado por SSH el 24 nov) | 3.14.4, la del sistema (verificado el 24 nov) |
| Arduino Uno | Arduino IDE 2 o `arduino-cli` | — |

## Pi (`borde/`)
| Librería | Versión | Para qué | Licencia |
|---|---|---|---|
| opencv-python-headless | 5.1.0.95 | Cámara y detección YuNet | Apache-2.0 |
| numpy | 2.5.5 | Arreglos (pide Python ≥ 3.12) | BSD-3-Clause |
| paho-mqtt | 2.2.0 | Cliente MQTT | EPL-2.0 o BSD-3-Clause |
| sounddevice | 0.5.6 | Grabar y reproducir audio | MIT |
| silero-vad | 6.3 | Detectar cuándo alguien habla (pasa al servidor si se acepta Pipecat) | MIT (**no verificado**: PyPI no lo declara) |
| onnxruntime | 1.32.0 | Motor de silero-vad (pide Python ≥ 3.11) | MIT |
| pyserial | 3.5 | Hablar con el Arduino | BSD-3-Clause |
| pydantic | 2.14.4 | Validar la configuración | MIT |
| pyyaml | 6.0.4 | Leer `servos.yaml` | MIT |

Que haya ruedas listas para `aarch64` de opencv y onnxruntime en la Pi 3B está **no verificado**; si no las hay, se usa piwheels o el paquete de `apt`.

## Servidor (`servidor/`)
| Librería o programa | Versión | Para qué | Licencia |
|---|---|---|---|
| fastapi + uvicorn | 0.165.0 + 0.54.0 | Endpoints HTTP (audio, panel) | MIT + BSD-3-Clause |
| openai (cliente) | 3.58.0 | Hablar con la API estándar; apunta a Ollama del lab, no a OpenAI | Apache-2.0 |
| paho-mqtt | 2.2.0 | Cliente MQTT | EPL-2.0 o BSD-3-Clause |
| pipecat-ai | 1.17.0 | Turno de voz: *streaming*, interrupciones, fin de turno (pide Python ≥ 3.11) | BSD-2-Clause |
| speech-to-speech | 1.1.0 | Alternativa a Pipecat (la de Reachy Mini) | Apache-2.0 |
| Smart Turn | v3.2 | Fin de turno por la entonación (8 MB, CPU) | BSD-2-Clause |
| sherpa-onnx | 2.0.3 | VAD, voz a texto y texto a voz en una sola librería | Apache-2.0 |
| whisper.cpp / pywhispercpp | 1.9.6 / 1.5.1 | Voz a texto (respaldo) | MIT |
| faster-whisper | 1.2.1 | Voz a texto (respaldo) | MIT |
| piper-tts | 1.8.0 | Texto a voz, solo si sherpa-onnx no sirve | GPL-3.0 o posterior |
| opencv-python-headless | 5.1.0.95 | Reconocer caras con SFace | Apache-2.0 |
| mediapipe | 1.2.3 | Labios para saber quién habla (etapa E3) | Apache-2.0 |
| pydantic / pyyaml | 2.14.4 / 6.0.4 | Configuración | MIT |
| Ollama | 0.40.17 | Servidor de modelos | MIT |
| Mosquitto | 2.1.4 o la de `apt` | Broker MQTT | EPL-2.0 / EDL-1.0 |

## Arduino (`firmware/`)
| Librería | Versión | Para qué | Licencia |
|---|---|---|---|
| Adafruit PWM Servo Driver Library | 3.0.3 | Manejar los PCA9685 por I2C | BSD |
| ServoEasing | 3.6.0 | Movimiento suave y sincronizado, con soporte de PCA9685 | GPL-3.0 (por eso `firmware/` va en GPL-3.0) |

## Herramientas
| Herramienta | Versión | Para qué |
|---|---|---|
| uv | 0.13.9 | Entornos y versiones de Python |
| ruff | 0.17.6 | Estilo y errores comunes |
| pytest | 9.2.0 | Pruebas |
| Quartz | 5.2.2 | Publicar los docs en GitHub Pages (opcional) |

## Modelos (se eligen midiendo en E0)
| Tipo | Candidatos | Licencia |
|---|---|---|
| LLM | `qwen3.5:2b`, `qwen3.5:4b`, `gemma4:e2b`, `gemma4:e4b`, `llama3.2:3b`, `lfm2`, `granite4`, `ministral-3` | Cada uno con la suya; revisar antes de fijar (LFM2 no es Apache) |
| Voz a texto | Parakeet TDT 0.6B v3 int8, Canary 180M flash int8, Whisper `small` (todos en sherpa-onnx) | Parakeet y Canary: CC-BY-4.0 (**no verificado** por modelo) |
| Caras | YuNet (detector) y SFace (reconocimiento), de OpenCV Zoo; AuraFace v1 (reconocimiento) | Apache-2.0 (**no verificado** por modelo en OpenCV Zoo) |
| Voz | Piper `es_ES` (carlfm, davefx, sharvard, mls), `es_MX` (ald, claude), `es_AR` (daniela); Kokoro v1.1 (`ef_dora`, `em_alex`, `em_santa`) | Varía por voz; revisar cada una |

Relacionado: [ADR-0009](../decisiones/0009-estructura-del-codigo.md) · Up: [especificaciones](README.md)
