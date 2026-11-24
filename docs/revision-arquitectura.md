---
title: Revisión de arquitectura y herramientas
date: 2026-11-24
tags: [arquitectura, revision, herramientas]
---
# Revisión de arquitectura y herramientas (24 nov 2026)

**Por qué existe.** El 24 nov se decidió que el código hecho hasta el 21 nov queda fuera por ahora. Antes de escribir código nuevo hay que revisar la arquitectura y comprobar que, en cada pieza, se elige la mejor herramienta y la mejor forma de hacerla, no la primera que apareció. Esta revisión compara cada propuesta de los ADR con las alternativas que existen hoy. Las versiones y licencias se verificaron el 24 nov en PyPI y GitHub.

**Qué cambia y qué no.** Ningún ADR pasa a «aceptada» por esta revisión. Lo que cambia es **qué se mide** en la etapa E0, y dos ADR que faltaban. La escala TRL va de 1 (idea) a 9 (probado en uso real).

## Resultado en una tabla
| # | Pieza | ADR | Propuesta anterior | Mejor alternativa encontrada | Veredicto |
|---|---|---|---|---|---|
| 1 | Turno de conversación (escuchar, cortar, responder, dejarse interrumpir) | [0007](decisiones/0007-voz-y-conversacion.md) | Máquina de estados propia con FastAPI y MQTT | **Pipecat 1.17.0** (BSD-2-Clause, Python ≥ 3.11): un *pipeline* de voz que ya resuelve el *streaming*, las interrupciones y la detección del fin de turno | **Cambiar la forma.** El turno de voz se arma sobre Pipecat; el orquestador propio queda solo para los estados del robot (mirada, expresión). Se confirma con un prototipo en E0 |
| 2 | Fin de turno | 0007 | silero-vad con un silencio fijo | silero-vad + **Smart Turn v3.2** (BSD-2-Clause): un modelo de 8 MB para CPU que decide por la entonación si la persona terminó; incluye español entre sus 23 idiomas | **Agregar.** Un silencio fijo corta a quien hace pausas para pensar |
| 3 | Voz a texto | 0007 | whisper.cpp 1.9.6 o faster-whisper 1.2.1 | **Parakeet TDT 0.6B v3** (NVIDIA, 25 idiomas, con español) o **Canary 180M flash** (inglés, español, alemán y francés), los dos en int8 por **sherpa-onnx 2.0.3** (Apache-2.0) | **Medir los tres.** Parakeet es el favorito: un proyecto reporta 17 veces el tiempo real en int8 con un i7-4790 sin GPU (Haswell, que sí tiene AVX2; en el Xeon sin AVX2 está **no verificado**) |
| 4 | Texto a voz | 0007 | Piper 1.8.0 (GPL-3.0) como proceso aparte | **sherpa-onnx** corre las voces de Piper en español (es_ES, es_MX, es_AR) y **Kokoro** multilingüe v1.1 (3 voces en español: `ef_dora`, `em_alex`, `em_santa`), sin el código GPL de Piper | **Cambiar la forma.** Una sola librería para VAD, voz a texto y texto a voz. La voz se elige escuchando. Cada modelo de voz tiene su propia licencia, que hay que revisar |
| 5 | Micrófono, eco y dirección de la voz | **falta** → [0010](decisiones/0010-audio-de-la-cabeza.md) | Un micrófono USB cualquiera | **Arreglo de micrófonos con DSP**, como el ReSpeaker XVF3800: 4 micrófonos con cancelación de eco, *beamforming*, dirección de llegada, supresión de ruido y VAD en el chip; USB, y funciona con Raspberry Pi OS | **ADR nuevo.** Sin cancelación de eco, el robot se escucha a sí mismo y no se le puede interrumpir. La dirección de llegada le dice hacia dónde mirar cuando alguien habla fuera de cámara |
| 6 | LLM | [S0004](https://github.com/railab-usach/railab-servidor/blob/main/docs/decisiones/0004-servidor-llm.md) | Ollama con la API estándar y 5 candidatos | Igual, sumando a la medición modelos hechos para CPU: `lfm2` (Liquid AI), `granite4` (IBM, Apache-2.0) y `ministral-3`, los tres en la biblioteca de Ollama al 24 nov | **Mantener**, con más candidatos. La licencia de LFM2 no es Apache: hay que revisarla antes de fijarlo |
| 7 | Movimiento de los servos | [0006](decisiones/0006-control-de-servos.md) | Firmware propio que interpola | **ServoEasing 3.6.0** (librería de Arduino, GPL-3.0): curvas de suavizado, mueve varios servos sincronizados y maneja PCA9685 | **Cambiar la forma.** No se escribe la interpolación desde cero: solo el protocolo serial, los límites y el *watchdog*. Ojo: `firmware/` pasa a GPL-3.0, y la RAM del Uno (2 KB) con 20 servos está **no verificada** |
| 8 | Reconocer caras | [0004](decisiones/0004-vision.md) | SFace (OpenCV) | **AuraFace v1** (Apache-2.0, ResNet100 entrenada con la pérdida de ArcFace, compatible con InsightFace) | **Medir SFace contra AuraFace** en E4. El detector SCRFD que viene en el paquete de AuraFace es de InsightFace, con licencia no comercial: no se usa |
| 9 | Detectar caras | 0004 | YuNet en la Pi 3B | Sigue siendo la mejor opción liviana: 6,2 ms por cuadro a 160×120 en una Pi 4 (tabla de OpenCV Zoo). Para la Pi 3B no hay datos | **Mantener**; el reto E2-1 da el número |
| 10 | Mensajería | [0003](decisiones/0003-mensajeria.md) | MQTT (Mosquitto) | **Zenoh 1.10.2**: sin broker, con puentes a MQTT y a ROS 2, y aceptado como middleware alternativo de ROS 2 | **Mantener MQTT**: es más simple, se depura con `mosquitto_sub` y sobra para eventos chicos. Zenoh queda como el camino si algún día se integra ROS 2 |
| 11 | Expresión según lo que dice | [etapas](etapas.md) E3-6 | El LLM elige la emoción y la cara la pone | Lo mismo hacen FurChat (sobre Furhat) y el InMoov de la revista Make (vol. 93) | **Mantener**: ya lo validan otros |
| 12 | Sistema y despliegue | S0001, S0005, [0002](decisiones/0002-so-de-la-pi.md) | Ubuntu 26.04 LTS, Pi OS Lite de 64 bits, systemd + `uv` | — | **Mantener.** Nota: si alguna librería no acepta Python 3.14 (el del servidor), `uv` instala un Python 3.13 propio sin tocar el del sistema |
| 13 | Satélite de voz ya hecho | — | Pi propia | `linux-voice-assistant` 1.1.18 (Open Home Foundation, Apache-2.0); su antecesor `wyoming-satellite` quedó archivado en enero de 2026 | **Descartar**: los dos están hechos para Home Assistant, no para un robot |

## Cómo queda la arquitectura
```mermaid
flowchart LR
  subgraph PI["Pi 3B · cabeza"]
    ARR[Arreglo de micrófonos<br/>eco, ruido, dirección] -->|audio limpio| TX[Transporte de audio]
    CAM[Cámara] --> YU[YuNet] -->|caras| MQ1[MQTT]
    ARR -->|dirección de la voz| MQ1
    TX2[Audio de respuesta] --> PAR[Parlante del arreglo]
    ANI[Mezclador de animación] -->|poses| SER[USB serial]
  end
  subgraph UNO["Arduino Uno"]
    SER --> SE[ServoEasing + watchdog] --> PCA[2 × PCA9685] --> SV[20 servos]
  end
  subgraph SRV["hp-node-01"]
    PC[Pipecat: VAD + Smart Turn<br/>STT sherpa-onnx · LLM · TTS sherpa-onnx]
    ORQ[Orquestador de estados<br/>mirada y expresión]
    BRK[Mosquitto]
  end
  LLM[(Ollama · API estándar<br/>Xeon o norea-node)]
  TX <-->|WebSocket| PC
  PC -->|audio| TX2
  PC <--> LLM
  PC -->|eventos del turno| BRK
  MQ1 <--> BRK <--> ORQ
  ORQ -->|mirada, expresión| ANI
```
Cambios frente a la propuesta anterior:
- **El turno de voz sale del orquestador.** Lo maneja Pipecat en el servidor: recibe el audio continuo de la Pi y decide cuándo responder y cuándo callarse. El [orquestador](especificaciones/orquestador.md) queda para lo que es propio del robot (reposo, atención, a quién mirar, qué cara poner) y se entera del turno por MQTT.
- **La Pi ya no corta frases.** Solo transmite el audio limpio del arreglo (16 kHz mono son unos 256 kbit/s) y reproduce la respuesta. Eso le quita CPU y permite interrumpir al robot.
- **Una librería para todo el audio del servidor:** sherpa-onnx, con licencia Apache-2.0.
- Que Pipecat traiga ya servicios para sherpa-onnx está **no verificado**. Si no los trae, se escribe un servicio propio chico, porque sus servicios son intercambiables.

## Qué hacen los que ya lo hacen
| Proyecto | Cómo arma la conversación | Qué tomamos |
|---|---|---|
| **Reachy Mini** (Pollen Robotics y Hugging Face, abierto) | Una cascada local VAD → STT → LLM → TTS con la librería `speech-to-speech` 1.1.0 de Hugging Face (Apache-2.0): Silero, **Parakeet v3**, llama.cpp con Gemma 4 y Qwen3-TTS. El robot se conecta a esa cascada por un WebSocket con el formato de la API *Realtime* | La misma cascada y el mismo STT; separar el robot del motor de voz con un protocolo estándar. `speech-to-speech` es la alternativa a Pipecat que se mide en el prototipo |
| **Furhat** (comercial) | Un SDK con comprensión de intenciones, y un LLM para la charla abierta que marca gestos que se vuelven expresiones. Para hablar con varias personas usa la dirección de llegada del arreglo de micrófonos junto con el seguimiento de caras | La expresión elegida por el LLM y la dirección de llegada para saber quién habla |
| **InMoov oficial** (MyRobotLab, versión Nixie) | Java, con un chatbot de reglas AIML, OpenCV para seguir caras y voz con MimicSpeech. La versión con piel de silicona elige la expresión con IA (Make, vol. 93) | La piel y las expresiones; nada del software |
| **Home Assistant Assist** | Satélite Linux con Whisper, Piper y Ollama | Confirma que Piper y Whisper son el estándar casero; su satélite no sirve para un robot |
| Ameca (Engineered Arts) | **No verificado**: no se encontró documentación técnica pública | — |

**El patrón común:** el movimiento y la animación son locales y de tiempo real; la voz es una cascada con *streaming* y con un motor de turnos dedicado; el LLM se cambia sin tocar el robot. La arquitectura anterior seguía el patrón en lo primero y lo último. Lo que no tenía era un motor de turnos probado (lo íbamos a escribir nosotros) ni la cancelación de eco ni la dirección de llegada.

## Tecnologías fuera del encuadre
| Tecnología | TRL | Para qué serviría | Por qué no, o cuándo sí |
|---|---|---|---|
| Modelos de voz a voz (sin pasar por texto) | 7 | Menor latencia y entonación natural | Necesitan una GPU grande (**no verificado** cuánta). La cascada se puede depurar paso a paso |
| APIs en la nube (voz en tiempo real) | 9 | La mejor latencia y calidad | Se pagan por minuto, sacan del lab la voz de los visitantes (datos personales) y contradicen el principio de «local y $0». Como mucho, un modo feria opcional |
| Radar de presencia mmWave | 9 | Despertar al robot antes de que la cámara vea una cara, sin tomar imágenes | Es barato y no guarda datos personales. Candidato para E2 (precio en Chile **no verificado**) |
| Cámara con IA integrada (por ejemplo, OAK-D Lite) | 9 | Detecta caras y mide profundidad en la propia cámara, sin cargar la Pi | Cuesta bastante más que una webcam (**no verificado** cuánto en Chile). Solo si YuNet no da los cuadros en la Pi 3B |
| Servos de bus con realimentación (Feetech, Dynamixel) | 9 | Saber la posición real y detectar choques | La cabeza ya está armada con MG90S; cambiarlos obliga a rediseñar piezas |
| ROS 2 en la Pi | 9 | Es el estándar de la industria | No cabe bien en 1 GB. Si se necesita, va en el servidor con un puente ([ADR-0003](decisiones/0003-mensajeria.md)) |

## Qué cambia en E0
- **Sale** el reto de subir a `legado/` el código anterior.
- **Entra** un prototipo del turno de voz en `hp-node-01` con Pipecat y, como alternativa, con `speech-to-speech`: con un micrófono, medir el tiempo hasta la primera palabra y probar que el robot se deja interrumpir.
- El reto de voz a texto mide Whisper `small`, Parakeet v3 y Canary 180M, todos por sherpa-onnx.
- El reto de voces compara las de Piper y las de Kokoro en español.
- El reto del LLM suma `lfm2`, `granite4` y `ministral-3`.
- **Entra** un reto de ServoEasing: dos PCA9685 en el Uno, con la RAM libre medida y la suavidad del movimiento.

Ver [etapas](etapas.md) y [versiones](especificaciones/versiones.md).

## Fuentes (consultadas el 24 nov 2026)
- PyPI: `pipecat-ai` 1.17.0, `sherpa-onnx` 2.0.3, `speech-to-speech` 1.1.0, `eclipse-zenoh` 1.10.2, `silero-vad` 6.3, `kokoro-onnx` 0.6.1 (pide Python < 3.14).
- GitHub: [pipecat-ai/smart-turn](https://github.com/pipecat-ai/smart-turn) (v3.2, 23 idiomas); [k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (modelos Parakeet v3 int8, Canary 180M en-es-de-fr, Kokoro multilingüe v1.1 y voces de Piper en español); [ArminJo/ServoEasing](https://github.com/ArminJo/ServoEasing) (v3.6.0, GPL-3.0); [OHF-Voice/linux-voice-assistant](https://github.com/OHF-Voice/linux-voice-assistant); [rhasspy/wyoming-satellite](https://github.com/rhasspy/wyoming-satellite) (archivado).
- Modelos: [Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3); [velocidad de Parakeet en CPU](https://github.com/groxaxo/parakeet-tdt-0.6b-v3-fastapi-openai); [voces de Kokoro](https://huggingface.co/hexgrad/Kokoro-82M); [voces de Piper](https://huggingface.co/rhasspy/piper-voices); [AuraFace v1](https://huggingface.co/fal/AuraFace-v1); [benchmark de OpenCV Zoo](https://github.com/opencv/opencv_zoo/blob/master/benchmark/README.md).
- Hardware: [ReSpeaker XVF3800](https://wiki.seeedstudio.com/respeaker_xvf3800_introduction/).
- Pares: [Reachy Mini local](https://huggingface.co/blog/local-reachy-mini-conversation); [FurChat](https://arxiv.org/abs/2308.15214); [Furhat con varias personas](https://arxiv.org/html/2503.15496v2); [InMoov en Make, vol. 93](https://makezine.com/article/technology/robotics/skin-deep-evolving-inmoovs-facial-expressions-with-ai); [InMoov2 en Nixie](https://inmoov.fr/inmoov2-in-nixie/); [Zenoh como middleware de ROS 2](https://newsroom.eclipse.org/news/community-news/eclipse-zenoh-selected-alternate-ros-2-middleware).

Relacionado: [decisiones](decisiones/README.md) · [etapas](etapas.md) · Up: [documentación](README.md)
