---
title: "Especificación: simulador de la cabeza en el navegador"
date: 2026-12-18
tags: [especificacion, simulador, voz, vision]
---
# Especificación: simulador de la cabeza en el navegador

| Campo | Valor |
|---|---|
| Propósito | Usar la cámara, el micrófono y el parlante de un computador como ojos, oídos y voz de la cabeza, con el *backend* real en el servidor |
| Corre en | `hp-node-01`, tres contenedores (`servidor/simulador/compose.yaml`) + el navegador de quien lo usa |
| Etapa | E2 y E3 en simulación ([etapas](../etapas.md)) |
| Decisiones que lo rigen | [ADR-0007](../decisiones/0007-voz-y-conversacion.md), [ADR-0011](../decisiones/0011-la-mirada-se-cierra-en-la-pi.md), [ADR-0012](../decisiones/0012-gemelo-digital-de-la-cara.md), [ADR-0013](../decisiones/0013-simulador-en-el-navegador.md) |
| Estado | borrador: implementado y probado de punta a punta con voces sintéticas (18 dic); el libro de respuestas, solo con pruebas automáticas |

## Entradas y salidas
| Dirección | Canal | Nombre | Formato | Frecuencia |
|---|---|---|---|---|
| navegador → borde | WebSocket `/ws/vision`, binario | cuadro de la cámara | JPEG 320×240, calidad 0,8, **sin espejar** | ≤ 10/s, uno en vuelo a la vez |
| navegador → borde | WebSocket `/ws/vision`, texto | volumen de la voz que suena | `{"tipo":"boca","nivel":0.42}` (0–1) | ~30/s mientras suena voz |
| borde → navegador | WebSocket `/ws/vision`, texto | respuesta a cada cuadro | `{"tipo":"vision","caras":[…],"objetivo":7,"estado":"atencion","ms":14.2}` | una por cuadro |
| navegador → voz | WebSocket `/ws/voz`, binario | micrófono | PCM 16 bits, mono, 16 kHz, bloques de 320 muestras (20 ms); ceros mientras el robot habla | 50/s |
| voz → navegador | WebSocket `/ws/voz`, binario | voz del robot | PCM 16 bits, mono, 24 kHz | a ritmo de reproducción |
| voz → navegador | WebSocket `/ws/voz`, texto | eventos | `{"tipo":"estado","estado":"pensando"}` · `{"tipo":"texto","quien":"persona"\|"robot","texto":…}` · `{"tipo":"ruta","ruta":"ficha","ficha":"pendulo-que-es","puntaje":0.91,"libro":"…"}` · `{"tipo":"latencia","ms":2140}` · `{"tipo":"interrumpir"}` | al ocurrir |
| sale | MQTT | `inmoov/servos/pose` (borde) | contrato | 25 Hz, solo con navegador conectado |
| sale | MQTT | `inmoov/estado` (borde: `reposo`, `atencion`; voz: `escuchando`, `pensando`, `hablando`) | contrato, retenido | al cambiar |
| sale | MQTT | `inmoov/vision/caras` (borde) · `inmoov/expresion` (voz: `pensando` y la que pida la ficha) | contrato | 2 Hz · al ocurrir |

Las caras van en coordenadas de la cámara: `x` e `y` de −1 a 1 (`x` positiva a la derecha de la imagen, `y` hacia arriba), `ancho` como fracción del ancho de la imagen, `dist_m` estimada con una cara de 0,15 m de ancho.

## Dependencias
| Pieza | Versión fijada | Para qué | Licencia |
|---|---|---|---|
| opencv-python-headless + YuNet 2026may | 5.1.0.95 + sha256 `ebafce4e…f0f0` | Caras | Apache-2.0 + MIT |
| websockets | 17.4 | Servidor del borde | BSD-3-Clause |
| pipecat-ai (extras `websocket, piper, moonshine, ollama, silero`) | 1.19.0 | Turno de voz | BSD-2-Clause |
| sherpa-onnx + Parakeet TDT 0.6B v3 int8 | 2.0.4 | Voz a texto | Apache-2.0 + CC-BY-4.0 |
| uvicorn | 0.58.0 | Servidor de la voz | BSD-3-Clause |
| piper-tts + voz `es_ES-davefx-medium` | 1.9.2 | Texto a voz | GPL-3.0-or-later + CC0 |
| Caddy | 2.11.9 (`caddy:2.11.9-alpine`) | Una sola puerta, mismo origen | Apache-2.0 |

Más detalle y licencias en [versiones](versiones.md) y en el [ADR-0013](../decisiones/0013-simulador-en-el-navegador.md#licencias).

## Configuración
Todas en `servidor/simulador/.env` (plantilla comentada en `.env.ejemplo`).

| Variable | Por defecto | Qué controla |
|---|---|---|
| `GEMELO_IP` | — (obligatoria) | Dónde escuchan el MQTT y el visor del gemelo |
| `LLM_BASE_URL` | — (obligatoria) | LLM con la API estándar; norea-node se usa cambiando solo esto |
| `MODO` · `MODO_FIJO` | `solo_libro` · `0` | Si el LLM puede contestar lo que no está en las fichas (`completo`), y si la página puede cambiarlo (`?modo=` en `/ws/voz`) |
| `MAQUETAS` | `1` | Con `0` solo valen las fichas revisadas |
| `LLM_MODELO` · `LLM_MANTENER` | `qwen3:1.7b` · `1` | Modelo y si se mantiene cargado mientras corre el simulador |
| `FIN_TURNO_MAX_S` | 1,5 s | Silencio máximo si Smart Turn cree que la frase no terminó |
| `VAD_PAUSA_S` | 0,3 s | Silencio con que el VAD cierra cada tramo que se transcribe |
| `STT_MOTOR` · `TTS_VOZ` | `parakeet` · `es_ES-davefx-medium` | Voz a texto (`moonshine` como alternativa) y voz del robot |
| `LOG_LEVEL` | `INFO` | Con `DEBUG` el registro guarda lo que entendió de cada persona: solo para diagnosticar (ADR-0008) |
| `CAMARA_HFOV_GRADOS` · `CAMARA_VFOV_GRADOS` | 60 · 45 | Campo de visión de la cámara |
| `SIM_BIND` · `SIM_PUERTO` | `127.0.0.1` · 8092 | Dónde escucha la página |

## Pseudocódigo
```text
navegador (app.js, voz.js, microfono.js):
    cada 100 ms, si no hay cuadro en vuelo: dibujar la cámara en 320×240, mandar JPEG por /ws/vision
    al recibir {vision}: dibujar recuadros (verde = objetivo), mostrar estado y ms
    micrófono → pasabajos 6,5 kHz (4.º orden) → interpolar a 16 kHz → bloques de 20 ms → /ws/voz
        (mientras suena el robot y 300 ms después: mandar ceros)
    al recibir audio: encolarlo tras el anterior → medir volumen (antes del retardo) → retardo 100 ms → parlante
    cada 33 ms mientras suena voz: nivel = (dB + 50) / 35 recortado a 0–1 → {boca} por /ws/vision

borde (sim.py), un navegador a la vez (el nuevo cierra al anterior con 4000):
    al recibir JPEG: caras = YuNet(cuadro); procesar(caras, t)
        estado = atención(pista más cercana): reposo ↔ atencion (entra < 1,5 m; vuelve a reposo tras 10 s sin nadie)
        si atiende: salto = mirada.mirar(ángulos de la cara); si salto > 33°: parpadeo.disparar()
        microsacadas exploran solo en reposo
    al recibir {boca}: boca.nivel(nivel, t)
    cada 20 ms: pose = mezclador.muestra(t); cada 40 ms, si hay navegador: publicar inmoov/servos/pose

voz (bot.py, Pipecat), una conversación a la vez:
    al encender y cada 4 min: precargar el LLM leyendo el prompt de sistema (caché de prefijo de Ollama)
    VAD (VAD_PAUSA_S) → Smart Turn (máx. FIN_TURNO_MAX_S) → Parakeet por tramo → libro de respuestas
        ficha, «no lo sé», límite o pregunta de vuelta → oraciones ya escritas
        nada calza y MODO=completo y el LLM responde → LLM con los 3 últimos mensajes (sin «thinking»)
    → limpieza (quita emojis y, si la respuesta parte repitiendo a la persona, esa parte) → audio grabado, o Piper, oración por oración
    al cerrar el turno: una fila en /registro/turnos.db, sin lo que se dijo
    al terminar el turno (Smart Turn o el máximo de silencio): expresión y estado «pensando» a los 0,3 s de que
        la persona calló (de inmediato si ya pasaron); en una pausa a media frase la cara no cambia
    al empezar a hablar el robot: expresión de la ficha, estado «hablando», medir latencia
    al terminar de hablar: estado «atencion»
```

## Errores y modo degradado
- **Sin navegador:** el borde no publica poses (el editor del gemelo queda libre) y la voz no corre.
- **Sin cámara o sin cuadros por 1 s:** el borde procesa «ninguna cara» y a los 10 s pasa a `reposo`.
- **Sin LLM:** el robot contesta solo con el libro.
- **Libro nuevo con errores:** no se publica; si el que está en uso no se puede leer, se usa el anterior.
- **Sin ningún libro:** `/salud` responde 503 y el robot dice que no tiene respuestas cargadas.
- **Página sin contexto seguro:** la página avisa que no puede usar cámara ni micrófono y explica cómo entrar.
- **Se corta un WebSocket:** la visión reintenta cada 2 s; la voz termina la conversación (se vuelve a abrir con el botón).

## Pruebas de aceptación
1. `cd borde && uv run pytest`: incluye `tests/test_sim.py` (cara cercana → atención y giro; cara lejana no despierta; reposo a los 10 s; la boca sigue al nivel; texto no JSON no rompe).
   Y en `servidor/simulador/voz/`: `uv run --no-project --with pytest pytest -q test_limpieza.py` (15 pruebas del filtro de eco y emojis, con las frases que dijo el modelo).
   El libro, su examen, la publicación y el registro: `uv run --no-project --with pytest --with pyyaml pytest -q test_libro.py`. El libro dentro de Pipecat, con una voz falsa: `test_responder.py` (el comando está en el archivo). Las dos corren en CI.
   El filtro armado dentro de Pipecat se prueba en el contenedor con `probar_filtro.py` (7 casos; el comando está en el archivo).
   La latencia del turno se mide con `servidor/simulador/herramientas/medir_turnos.js` y las preguntas de `voces_de_prueba.py` (pasos en el archivo).
2. Con una foto con una cara como cámara: estado `atencion`, recuadro verde y el gemelo gira hacia ella.
3. Con una pregunta grabada como micrófono: aparece la transcripción, el robot responde con voz y la mandíbula se mueve mientras suena; la latencia aparece en la página.

## Qué aprendes haciéndolo
WebSocket y audio en el navegador (AudioWorklet, remuestreo, filtros), turnos de voz con Pipecat, y cómo separar lo rápido (mirada, en el borde) de lo lento (conversación, en el servidor).

Relacionado: [simulador](../../servidor/simulador/README.md) · [contrato MQTT](contrato-mqtt.md) · [índice de especificaciones](README.md)
