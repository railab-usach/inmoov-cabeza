---
title: Etapas y retos
date: 2026-11-24
tags: [plan, etapas, retos]
---
# Etapas y retos

> [!NOTE]
> Esta página es la lista completa de retos y lo que se aprende con cada uno. **El orden y lo que tiene que cumplir cada reto** están en la [hoja de ruta](hoja-de-ruta.md) y los [requisitos](requisitos.md). Cuando un hito se activa, sus retos pasan al [tablero](https://github.com/orgs/railab-usach/projects/1) como tareas pautadas (código `M-xx`).

No hay fecha fija. Cada etapa se corta en **retos** independientes: cualquiera toma el que quiera, solo o con alguien más, y lo avisa en el grupo para no duplicar trabajo. No hay presión. Si un reto se estanca, quien coordina lo toma y el proyecto sigue avanzando. Cada reto dice qué se aprende, para que sirva también como ruta para quien llega.

Dificultad: ★ para empezar · ★★ con algo de base · ★★★ desafiante.

## E0 · Base: saber qué tenemos y medir
| Reto | ★ | Qué aprendes | Entregable |
|---|---|---|---|
| E0-1 Prototipo del turno de voz en `hp-node-01`: Pipecat contra `speech-to-speech`, con un micrófono | ★★★ | Agentes de voz, *streaming*, interrupciones | Tiempo hasta la primera palabra y si se deja interrumpir ([ADR-0007](decisiones/0007-voz-y-conversacion.md)) |
| E0-2 Inventario de `hp-node-01` y de la Pi con `herramientas/inventario.sh` | ★ | Linux, SSH | Fichas de hardware completas |
| E0-3 Formatos de la cámara (`v4l2-ctl`) y CPU de la Pi con el stream abierto | ★ | Video en Linux | Datos para [ADR-0005](decisiones/0005-video.md) |
| E0-4 Medición de LLM en el Xeon: 8 modelos (Ollama contra `llama-server`), 10 preguntas en español | ★★ | API estándar, medir rendimiento | Tabla con tiempo al primer token, tokens/s y calidad |
| E0-5 Medición de voz a texto con sherpa-onnx: Parakeet v3, Canary 180M y Whisper `small` | ★★ | STT, CPU sin AVX2 | Tabla de tiempo y errores en 20 frases |
| E0-6 Escuchar las voces de Piper y de Kokoro en español (con sherpa-onnx) y elegir una | ★ | TTS, licencias de voces | Voz elegida y su licencia |
| E0-7 Mosquitto en `hp-node-01` y un «hola» MQTT desde tu notebook | ★ | Publicar y suscribir | Mensaje visto en `mosquitto_sub` |
| E0-8 Escribir una especificación pendiente con la [plantilla](especificaciones/plantilla-modulo.md) | ★★ | Diseño antes de programar | Especificación en estado «borrador» |
| E0-9 ServoEasing con los dos PCA9685 en el Uno: RAM libre y suavidad | ★★ | Arduino, I2C, curvas de movimiento | Dato para [ADR-0006](decisiones/0006-control-de-servos.md): ¿caben 20 servos en el Uno? |

## E1 · Vida: que parezca vivo, sin IA
| Reto | ★ | Qué aprendes | Entregable |
|---|---|---|---|
| E1-1 Firmware del Arduino: 2 PCA9685, interpolación, límites y watchdog | ★★★ | C++ embebido, I2C, tiempo real | `firmware/` y su especificación |
| E1-2 Calibrar los 20 servos y llenar `servos.yaml` | ★★ | Límites mecánicos, cuidado de piezas | [`servos.yaml`](../config/servos.yaml) completo |
| E1-3 Fuente de los servos, cableado y tierra común documentados | ★ | Potencia, seguridad eléctrica | Diagrama y fotos en [hardware](hardware/README.md) |
| E1-4 Mezclador de animación en la Pi: parpadeo, microsacadas, «respiración» ([estado del arte](estado-del-arte/animacion-en-reposo.md), [especificación](especificaciones/animacion-en-reposo.md); probado en el gemelo el 18 dic) | ★★ | Animación por capas, ruido suave | Cabeza en reposo que parece viva |
| E1-5 Expresiones por unidades de acción (FACS): atento, pensando, contento, sorpresa, duda | ★★ | Cómo se describe una cara | Cinco expresiones que se llaman por nombre |
| E1-6 Gemelo digital de la cara: URDF desde `servos.yaml`, puente MQTT → ROS 2 y visor en el navegador ([ADR-0012](decisiones/0012-gemelo-digital-de-la-cara.md)) | ★★ | ROS 2, URDF, cinemática | Probar expresiones y mirada sin el robot |

## E2 · Mirada: mirar a quien tiene al frente
| Reto | ★ | Qué aprendes | Entregable |
|---|---|---|---|
| E2-1 Detectar caras con YuNet en la Pi y medir los cuadros por segundo | ★★ | OpenCV, redes neuronales en CPU | `inmoov/vision/caras` publicado |
| E2-2 Seguir la cara: ojos rápidos, cuello lento, sin oscilar (primera versión en el [simulador](../servidor/simulador/README.md), 18 dic) | ★★★ | Control (PID o filtro), cinemática del cuello de 3 servos | Sigue a una persona a 1 m |
| E2-3 Convergencia de los ojos según la distancia | ★★ | Geometría, estimación de distancia | Los ojos convergen al acercarse alguien |
| E2-4 Orquestador, versión mínima: reposo ↔ atención | ★★ | Máquinas de estado | [Orquestador](especificaciones/orquestador.md) en marcha |
| E2-5 Girar hacia quien habla con la dirección de llegada del arreglo | ★★ | Audio espacial, fusión con la cámara | Mira a quien habla aunque esté fuera de cámara ([ADR-0010](decisiones/0010-audio-de-la-cabeza.md)) |

## E3 · Voz: escuchar y responder
| Reto | ★ | Qué aprendes | Entregable |
|---|---|---|---|
| E3-1 Arreglo de micrófonos en la Pi y audio continuo al servidor | ★★ | Audio digital, cancelación de eco | Audio limpio en el servidor, sin la voz del robot ([ADR-0010](decisiones/0010-audio-de-la-cabeza.md)) |
| E3-2 Voz a texto con sherpa-onnx dentro del turno de voz (Parakeet v3 en el [simulador](../servidor/simulador/README.md), 18 dic) | ★★ | STT, *pipelines* | Transcripción en vivo en `hp-node-01` |
| E3-3 Turno completo con LLM en *streaming*, fin de turno con Smart Turn e interrupciones (en el [simulador](../servidor/simulador/README.md), sin interrupciones todavía: por turnos) | ★★★ | Asincronía, LLM | Turno completo en menos de 3 s |
| E3-4 Voz (sherpa-onnx) oración por oración y reproducción en la Pi (con Piper y en el navegador, en el [simulador](../servidor/simulador/README.md)) | ★★ | TTS, colas | El robot habla mientras sigue pensando |
| E3-5 Mandíbula según la envolvente del audio (en el [simulador](../servidor/simulador/README.md): volumen medido en el navegador) | ★★ | Procesamiento de señales | Boca sincronizada con la voz |
| E3-6 Emoción de la respuesta → expresión | ★★ | *Prompting*, salidas estructuradas | Pone cara según lo que dice |

## E4 · Memoria: reconocer y recordar
| Reto | ★ | Qué aprendes | Entregable |
|---|---|---|---|
| E4-1 Enrolar integrantes con consentimiento (SFace contra AuraFace) | ★★★ | Vectores de cara, privacidad | Reconoce y saluda a 5 integrantes; gana el que menos se equivoque |
| E4-2 Fichas por persona escritas por el LLM | ★★ | Memoria estructurada | Recuerda de qué se habló la vez anterior |
| E4-3 Visitantes temporales y borrado al final del día | ★★ | Ley de datos personales | Revisión: cero biométricos de visitantes |

## Después
- **Feria:** modo degradado si cae la red o la GPU, y un kit probado fuera del lab.
- **Piel de silicona** y detalles de los ojos (iris pintado, retina de acrílico).
- **Clúster** con los tres Z420, cuando haya fuentes ([railab-servidor](https://github.com/railab-usach/railab-servidor)).

Relacionado: [ADR-0001](decisiones/0001-objetivo-y-principios.md) · [ruta de aprendizaje](guias/ruta-de-aprendizaje.md) · Up: [documentación](README.md)
