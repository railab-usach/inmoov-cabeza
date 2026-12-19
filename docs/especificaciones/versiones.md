---
title: Versiones fijadas
date: 2026-11-24
tags: [especificacion, versiones]
---
# Versiones fijadas

Verificadas el **24 nov 2026** en PyPI y en las páginas de versiones de GitHub, y ampliadas ese día con la [revisión de arquitectura](../revision-arquitectura.md). El **18 dic** se actualizó lo que usa el [simulador](../../servidor/simulador/README.md) (instalado y corriendo en `hp-node-01`). Se cambian en bloque: se edita esta tabla, se corre `uv lock` y se anota en la [bitácora](../bitacora/README.md). El archivo `uv.lock` de cada parte manda; esta tabla es para leer.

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
| websockets | 17.4 | Servidor del modo simulador (extra `sim`; hoy solo corre en el servidor) | BSD-3-Clause |

Que haya ruedas listas para `aarch64` de opencv y onnxruntime en la Pi 3B está **no verificado**; si no las hay, se usa piwheels o el paquete de `apt`.

## Servidor (`servidor/`)
| Librería o programa | Versión | Para qué | Licencia |
|---|---|---|---|
| fastapi + uvicorn | 0.168.3 + 0.58.0 | Servicio de voz del simulador (fastapi llega con Pipecat) | MIT + BSD-3-Clause |
| openai (cliente) | 3.73.0 (llega con Pipecat) | Hablar con la API estándar; apunta a Ollama del lab, no a OpenAI | Apache-2.0 |
| paho-mqtt | 2.2.0 | Cliente MQTT | EPL-2.0 o BSD-3-Clause |
| pipecat-ai | 1.19.0, extras `websocket, piper, moonshine, ollama, silero` | Turno de voz: *streaming*, interrupciones, fin de turno (pide Python ≥ 3.11). Trae Silero VAD y Smart Turn v3.2 | BSD-2-Clause |
| speech-to-speech | 1.1.0 | Alternativa a Pipecat (la de Reachy Mini) | Apache-2.0 |
| Smart Turn | v3.2 | Fin de turno por la entonación (8 MB, CPU) | BSD-2-Clause |
| sherpa-onnx | 2.0.4 | Voz a texto con Parakeet v3 en el simulador; también sirve para VAD y texto a voz | Apache-2.0 |
| whisper.cpp / pywhispercpp | 1.9.6 / 1.5.1 | Voz a texto (respaldo) | MIT |
| faster-whisper | 1.2.1 | Voz a texto: **descartado en CPU** (Whisper small tardó 6,6 s por frase en el Xeon, 18 dic) | MIT |
| piper-tts | 1.9.2 | Texto a voz del simulador, por Pipecat (para distribuir, la misma voz con sherpa-onnx) | GPL-3.0 o posterior |
| moonshine-voice | 0.1.6 (llega con Pipecat) | Voz a texto alternativa (`STT_MOTOR=moonshine`) | Código MIT; modelos no ingleses con licencia comunitaria |
| Caddy | 2.11.9 (`caddy:2.11.9-alpine`) | Puerta única del simulador | Apache-2.0 |
| opencv-python-headless | 5.1.0.95 | Reconocer caras con SFace | Apache-2.0 |
| mediapipe | 1.2.3 | Labios para saber quién habla (etapa E3) | Apache-2.0 |
| pydantic / pyyaml | 2.14.4 / 6.0.4 | Configuración | MIT |
| Ollama | 0.40.16 instalada en `hp-node-01` (verificado el 18 dic) | Servidor de modelos | MIT |
| Mosquitto | 2.1.4 o la de `apt` | Broker MQTT | EPL-2.0 / EDL-1.0 |

## Arduino (`firmware/`)
| Librería | Versión | Para qué | Licencia |
|---|---|---|---|
| Adafruit PWM Servo Driver Library | 3.0.3 | Manejar los PCA9685 por I2C | BSD |
| ServoEasing | 3.6.0 | Movimiento suave y sincronizado, con soporte de PCA9685 | GPL-3.0 (por eso `firmware/` va en GPL-3.0) |

## Herramientas
| Herramienta | Versión | Para qué |
|---|---|---|
| uv | 0.14.0 en las imágenes Docker (verificado al construir, 18 dic) | Entornos y versiones de Python |
| ruff | 0.17.6 | Estilo y errores comunes |
| pytest | 9.2.0 | Pruebas |
| Quartz | 5.2.2 | Publicar los docs en GitHub Pages (opcional) |

## Modelos (se eligen midiendo en E0)
| Tipo | Candidatos | Licencia |
|---|---|---|
| LLM | `qwen3.5:2b`, `qwen3.5:4b`, `gemma4:e2b`, `gemma4:e4b`, `llama3.2:3b`, `lfm2`, `granite4`, `ministral-3` | Cada uno con la suya; revisar antes de fijar (LFM2 no es Apache) |
| Voz a texto | Parakeet TDT 0.6B v3 int8, Canary 180M flash int8, Whisper `small` (todos en sherpa-onnx) | Parakeet v3: CC-BY-4.0 (ficha en Hugging Face, verificado el 18 dic); Canary: **no verificado** |
| Caras | YuNet (detector) y SFace (reconocimiento), de OpenCV Zoo; AuraFace v1 (reconocimiento) | YuNet: MIT (archivo `LICENSE` de su carpeta, verificado el 18 dic); el repositorio OpenCV Zoo es Apache-2.0; SFace: **no verificado** |
| Voz | Piper `es_ES` (carlfm, davefx, sharvard, mls), `es_MX` (ald, claude), `es_AR` (daniela); Kokoro v1.1 (`ef_dora`, `em_alex`, `em_santa`) | Varía por voz; revisar cada una |

### Fijados en el simulador (18 dic)
| Pieza | Modelo exacto | De dónde | Licencia |
|---|---|---|---|
| Caras | YuNet `face_detection_yunet_2026may.onnx`, sha256 `ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0` | OpenCV Zoo, commit `26cc381` (`borde/herramientas/bajar_modelos.py`) | MIT |
| Voz a texto | `sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8` (642 MB) | Versiones de sherpa-onnx en GitHub (`servidor/simulador/voz/bajar_parakeet.py`) | CC-BY-4.0 |
| LLM | `qwen3:1.7b` (Q4_K_M, 2,0 B parámetros), sin «thinking» | Ollama del servidor | Apache-2.0 |
| Voz | Piper `es_ES-davefx-medium` (22 050 Hz) | `rhasspy/piper-voices` | Datos CC0 |
| VAD y fin de turno | Silero VAD y Smart Turn v3.2 (versión CPU, int8) | Dentro de pipecat-ai 1.19.0 | MIT y BSD-2-Clause |

Relacionado: [ADR-0009](../decisiones/0009-estructura-del-codigo.md) · [ADR-0013](../decisiones/0013-simulador-en-el-navegador.md) · Up: [especificaciones](README.md)
