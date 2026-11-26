---
title: "Especificación: orquestador"
date: 2026-11-24
tags: [especificacion, orquestador, ejemplo]
---
# Especificación: orquestador

> [!TIP]
> Es la especificación de ejemplo: muestra el nivel de detalle que deben tener todas.

> [!NOTE]
> Desde la [revisión de arquitectura](../revision-arquitectura.md) del 24 nov, el turno de voz (frase, STT, LLM y TTS) lo manejaría Pipecat ([ADR-0007](../decisiones/0007-voz-y-conversacion.md)). Si se acepta, esta especificación se reduce a los estados del robot. Se deja completa como ejemplo del nivel de detalle. Además, [ADR-0011](../decisiones/0011-la-mirada-se-cierra-en-la-pi.md) (propuesta, 26 nov) pasa los estados `reposo` y `atencion` a la Pi, para que la mirada no cruce la red.

| Campo | Valor |
|---|---|
| Propósito | Decide en qué estado está el robot y coordina la mirada, la expresión y la voz |
| Corre en | `hp-node-01`, servicio `inmoov-orquestador.service`, usuario `railab`, Python ≥ 3.12 |
| Etapa | E2 (solo la mirada) y E3 (completo) |
| Decisiones que lo rigen | [ADR-0001](../decisiones/0001-objetivo-y-principios.md), [ADR-0003](../decisiones/0003-mensajeria.md), [ADR-0007](../decisiones/0007-voz-y-conversacion.md) |
| Estado | borrador |

## Entradas y salidas
| Dirección | Canal | Nombre | Formato | Frecuencia |
|---|---|---|---|---|
| entra | MQTT | `inmoov/vision/caras` | [contrato](contrato-mqtt.md) | 10 Hz |
| entra | MQTT | `inmoov/audio/vad` | contrato | al cambiar |
| entra | MQTT | `inmoov/voz/terminado` | contrato | evento |
| entra | HTTP | `POST /frase` | WAV de 16 kHz, mono, 16 bits | una por frase |
| sale | MQTT | `inmoov/estado`, `inmoov/mirada/objetivo`, `inmoov/expresion`, `inmoov/voz/reproducir`, `inmoov/voz/detener` | contrato | ver contrato |
| sale | HTTP | `GET /voz/{id}.wav` | WAV de Piper | una por oración |
| llama a | HTTP | `LLM_BASE_URL` + `/chat/completions` | API estándar, con `stream=true` | una por turno |
| llama a | HTTP | `STT_URL` + `/transcribir` | WAV → `{"texto": ...}` | una por frase |

## Dependencias
| Librería | Versión | Para qué |
|---|---|---|
| paho-mqtt | 2.2.0 | Suscribirse y publicar |
| fastapi + uvicorn | 0.165.0 + 0.54.0 | Recibir frases y servir audio |
| openai (cliente) | 3.58.0 | API estándar en modo *stream*, apuntando a Ollama |
| pydantic | 2.14.4 | Validar la configuración y los mensajes |
| piper-tts | 1.8.0 | Se llama como proceso aparte (GPL) |

## Configuración
`MQTT_HOST`, `MQTT_PORT`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_MAX_TOKENS`, `LLM_TIMEOUT_S`, `STT_URL`, `TTS_VOZ`, `DIST_ATENCION_M`, `T_SIN_CARAS_S`, `T_PENSANDO_S` y `HISTORIAL_TURNOS`. Los tipos y valores por defecto están en [configuración](configuracion.md).

## Estado interno
| Variable | Tipo | Qué guarda |
|---|---|---|
| `estado` | Enum: `REPOSO`, `ATENCION`, `ESCUCHANDO`, `PENSANDO`, `HABLANDO` | Estado actual |
| `caras` | `dict[int, Cara]` (track → x, y, dist_m, conf, visto_ms) | Caras vistas en el último segundo |
| `objetivo` | `int` o `None` | Track de la persona con quien conversa |
| `historial` | `deque[Mensaje]` de largo máximo `2 × HISTORIAL_TURNOS` | Turnos recientes para el LLM |
| `voz_pendiente` | `set[int]` | IDs de oraciones enviadas que la Pi aún no termina |
| `turno_id` | `int` | Sube en cada frase; sirve para descartar respuestas viejas si lo interrumpen |
| `t_cambio_ms` | `int` | Cuándo cambió de estado por última vez |

## Máquina de estados
```mermaid
stateDiagram-v2
  [*] --> REPOSO
  REPOSO --> ATENCION: cara a menos de DIST_ATENCION_M
  ATENCION --> ESCUCHANDO: vad hablando=true
  ESCUCHANDO --> PENSANDO: llega POST /frase
  PENSANDO --> HABLANDO: primera oración lista
  HABLANDO --> ATENCION: voz_pendiente vacío
  HABLANDO --> ESCUCHANDO: vad hablando=true (lo interrumpen)
  ATENCION --> REPOSO: T_SIN_CARAS_S sin caras
```

## Pseudocódigo
```text
al_iniciar:
    cfg = Config.desde_env()                 # se detiene si falta algo
    mqtt.conectar(cfg.MQTT_HOST, cfg.MQTT_PORT, reconectar=True)
    mqtt.suscribir("inmoov/vision/caras", "inmoov/audio/vad", "inmoov/voz/terminado")
    cambiar_estado(REPOSO)

cambiar_estado(nuevo):
    estado = nuevo; t_cambio_ms = ahora()
    mqtt.publicar("inmoov/estado", {estado}, qos=1, retenido=True)
    registrar INFO "estado → nuevo"

al_recibir("inmoov/vision/caras", msg):
    actualizar caras con msg.caras; borrar las que no se ven hace más de 1000 ms
    si estado == REPOSO:
        c = cara más cercana con dist_m < DIST_ATENCION_M
        si c: objetivo = c.track; cambiar_estado(ATENCION)
    si estado != REPOSO y objetivo está en caras:
        mqtt.publicar("inmoov/mirada/objetivo", {x, y, dist_m} de caras[objetivo])
    si estado != REPOSO y objetivo no está en caras:
        objetivo = cara más cercana, o None

al_recibir("inmoov/audio/vad", msg):
    si msg.hablando y estado == ATENCION: cambiar_estado(ESCUCHANDO)
    si msg.hablando y estado == HABLANDO:          # lo interrumpen
        turno_id += 1; voz_pendiente.vaciar()
        mqtt.publicar("inmoov/voz/detener", {}); cambiar_estado(ESCUCHANDO)

al_recibir POST /frase (wav):
    si estado != ESCUCHANDO: responder 409 y salir
    turno_id += 1; mi_turno = turno_id
    cambiar_estado(PENSANDO)
    programar en T_PENSANDO_S: si estado == PENSANDO: publicar expresión "pensando"
    texto = stt(wav, timeout=5 s)  si falla → decir("¿Me repites?") y salir
    mensajes = [sistema(personalidad, ficha_de(objetivo))] + historial + [usuario(texto)]
    respuesta = ""
    para oracion en llm_por_oraciones(mensajes, stream=True, timeout=LLM_TIMEOUT_S):
        si mi_turno != turno_id: salir                 # llegó otra frase
        id = tts(oracion)                              # escribe /voz/{id}.wav
        voz_pendiente.agregar(id)
        mqtt.publicar("inmoov/voz/reproducir", {id, url, texto: oracion})
        si estado == PENSANDO: cambiar_estado(HABLANDO)
        respuesta += oracion
    historial.agregar(usuario(texto), asistente(respuesta))

al_recibir("inmoov/voz/terminado", msg):
    voz_pendiente.quitar(msg.id)
    si estado == HABLANDO y voz_pendiente vacío: cambiar_estado(ATENCION)

cada 1000 ms:
    si estado == ATENCION y no hay caras hace T_SIN_CARAS_S: objetivo = None; cambiar_estado(REPOSO)

llm_por_oraciones(mensajes):          # corta el stream en . ? ! y salto de línea
    buffer = ""
    para trozo en cliente.chat.completions.create(model=LLM_MODEL, messages=mensajes,
                                                  stream=True, max_tokens=LLM_MAX_TOKENS):
        buffer += trozo
        mientras buffer tenga un fin de oración: entregar la oración y quitarla del buffer
    si buffer no está vacío: entregar buffer
```

## Errores y modo degradado
| Falla | Qué hace |
|---|---|
| El LLM no responde en `LLM_TIMEOUT_S` | Dice una frase de respaldo («Déjame pensarlo mejor») y pone la expresión «duda» |
| Cae el STT | Pide que repitan; si falla tres veces seguidas, publica `estado: reposo` y avisa en el registro |
| Cae MQTT | paho reintenta solo; mientras tanto, el orquestador no cambia de estado |
| La Pi no avisa que terminó un audio | Si `voz_pendiente` lleva 30 s sin cambios, se vacía y vuelve a ATENCION |

## Pruebas de aceptación
1. **Máquina de estados** (`pytest`, sin red): se le inyecta la secuencia cara → vad → frase → voz terminada y se verifica cada transición.
2. **Con el broker:**
   ```bash
   mosquitto_pub -h hp-node-01 -t inmoov/vision/caras -m '{"v":1,"t":0,"caras":[{"track":1,"x":0,"y":0,"ancho":0.2,"dist_m":1.0,"conf":0.9}]}'
   ```
   Con eso, `inmoov/estado` debe pasar a `atencion`.
3. **Turno completo:** con un WAV grabado, `curl -X POST --data-binary @hola.wav http://hp-node-01:8080/frase`. Se mide el tiempo hasta la primera `inmoov/voz/reproducir`.

## Qué aprendes haciéndolo
Máquinas de estado, programación asíncrona, publicar y suscribir, *streaming* de un LLM y cómo se diseña para que algo falle con gracia.

Relacionado: [contrato MQTT](contrato-mqtt.md) · [configuración](configuracion.md) · Up: [especificaciones](README.md)
