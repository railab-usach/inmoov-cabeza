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
| `SALIDA_SERVOS` | texto | `gemelo` | — | Adónde va la pose: `gemelo`, `registro`, `nula` o `serial` ([ADR-0012](../decisiones/0012-gemelo-digital-de-la-cara.md)) |
| `ANIM_HZ` | entero | `50` | Hz | Ritmo del mezclador de animación |
| `POSE_HZ` | entero | `25` | Hz | Ritmo con que se publica `inmoov/servos/pose` |
| `ANIM_SEMILLA` | entero | (vacío) | — | Fija el azar de la animación para repetir una corrida |
| `YUNET_MODELO` | ruta | `borde/modelos/face_detection_yunet_2026may.onnx` | — | Detector de caras; lo baja `herramientas/bajar_modelos.py` |
| `CAMARA_HFOV_GRADOS`, `CAMARA_VFOV_GRADOS` | decimal | `60`, `45` | grados | Campo de visión de la cámara: convierte la posición en la imagen en ángulos |
| `SIM_HOST`, `SIM_PUERTO` | texto, entero | `127.0.0.1`, `8094` | — | Solo en modo simulador (`python -m inmoov_borde.sim`): dónde recibe la cámara del navegador |

Mientras no exista S-05, el borde usa el broker del gemelo: `MQTT_PORT=1884` (valor por defecto del borde). Ejemplo en [`borde/.env.ejemplo`](../../borde/.env.ejemplo).

## Gemelo digital (`servidor/gemelo/`, [ADR-0012](../decisiones/0012-gemelo-digital-de-la-cara.md))
Lo lee `docker compose`; el ejemplo comentado está en [`servidor/gemelo/.env.ejemplo`](../../servidor/gemelo/.env.ejemplo).
| Variable | Tipo | Por defecto | Qué controla |
|---|---|---|---|
| `BIND_IP` | texto | **obligatoria** | IP donde escuchan los servicios: la de Tailscale del servidor, o `127.0.0.1` para probar en tu computador |
| `EDITOR_PUERTO` | entero | `8091` | Editor de expresiones (lo que se abre en el navegador) |
| `VISOR_PUERTO` | entero | `8090` | Visor 3D Lichtblick |
| `PUENTE_PUERTO` | entero | `8765` | `foxglove_bridge`, al que se conecta el visor |
| `GEMELO_MQTT_PORT` | entero | `1884` | Broker propio del gemelo, distinto del de S-05 |
| `LOG_LEVEL` | texto | `INFO` | Igual que en las comunes |
| `GEMELO_MODELO` | texto | `i2head` | Dibujo de la cara: `i2head` (piezas impresas reales de la i2Head, la cabeza del lab, con cuello real y piel de silicona), `clasica` (cabeza InMoov clásica) o `cajas` |
| `GEMELO_PIEZAS_LAB` | ruta | (vacía) | Carpeta del servidor, fuera del repo, con las STL de la base del cuello de Vicente (no públicas); vacía = cuello sin esas piezas |

## Simulador (`servidor/simulador/`, [ADR-0013](../decisiones/0013-simulador-en-el-navegador.md))
Lo lee `docker compose`; el ejemplo comentado está en [`servidor/simulador/.env.ejemplo`](../../servidor/simulador/.env.ejemplo) y el detalle, en la [especificación](simulador.md#configuración).
| Variable | Tipo | Por defecto | Qué controla |
|---|---|---|---|
| `GEMELO_IP` | texto | **obligatoria** | Dónde escuchan el MQTT, el visor y el puente del gemelo |
| `LLM_BASE_URL` | texto | **obligatoria** | LLM con la API estándar (`http://<ip>:11434/v1`); norea-node se usa cambiando solo esto |
| `LLM_MODELO`, `LLM_MANTENER` | texto, 0/1 | `qwen3:1.7b`, `1` | Modelo y si se mantiene cargado mientras corre el simulador |
| `FIN_TURNO_MAX_S`, `VAD_PAUSA_S` | decimal (s) | `1.5`, `0.3` | Silencio máximo si Smart Turn duda; silencio que cierra cada tramo de voz |
| `STT_MOTOR`, `STT_MODELO`, `TTS_VOZ` | texto | `parakeet`, `small-streaming`, `es_ES-davefx-medium` | Voz a texto (o `moonshine`) y voz del robot |
| `SIM_BIND`, `SIM_PUERTO` | texto, entero | `127.0.0.1`, `8092` | Dónde escucha la página |
| `BORDE_PUERTO`, `VOZ_PUERTO` | entero | `8094`, `8093` | Puertos internos del borde y de la voz |
| `LOG_LEVEL` | texto | `INFO` | Con `DEBUG` la voz anota lo que entendió de cada persona: solo para diagnosticar |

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
