---
title: Contrato MQTT
date: 2026-11-24
tags: [especificacion, mqtt, contrato]
---
# Contrato MQTT

Es la frontera entre las partes. Si cada mensaje respeta este formato, cada módulo se prueba solo, con `mosquitto_pub` y `mosquitto_sub`, sin esperar a los demás. **Cambiar un tema o un campo es una decisión**: se abre un ADR y se sube `v`.

## Reglas comunes
- Broker: Mosquitto en `hp-node-01`, puerto 1883, solo en la red del lab y en Tailscale ([configuración](configuracion.md)).
- Cuerpo: JSON en UTF-8. Todo mensaje lleva `"v": 1` (versión del contrato) y `"t"` (milisegundos desde 1970, del reloj de quien lo manda).
- Coordenadas de imagen normalizadas de −1 a 1: `x` crece hacia la derecha e `y` hacia arriba; (0, 0) es el centro.
- Ángulos en grados, tiempos en milisegundos y distancias en metros.
- QoS 0 para lo que se repite (telemetría) y QoS 1 para órdenes y eventos que no se pueden perder.

## Temas
| Tema | Publica | Escucha | QoS | Retenido | Frecuencia |
|---|---|---|---|---|---|
| `inmoov/vision/caras` | visión (Pi); en el simulador, el borde | orquestador, panel | 0 | no | 10 Hz (2 Hz en el simulador) |
| `inmoov/estado` | orquestador; en el simulador, el borde (`reposo`, `atencion`) y la voz (`escuchando`, `pensando`, `hablando`) | todos | 1 | sí | al cambiar |
| `inmoov/mirada/objetivo` | orquestador | animación (Pi) | 0 | no | 10 Hz |
| `inmoov/expresion` | orquestador; en el simulador, la voz (`pensando`, `neutra`) | animación (Pi) | 1 | no | evento |
| `inmoov/voz/reproducir` | orquestador | audio (Pi) | 1 | no | una por oración |
| `inmoov/voz/detener` | orquestador | audio (Pi) | 1 | no | evento |
| `inmoov/voz/terminado` | audio (Pi) | orquestador | 1 | no | evento |
| `inmoov/audio/vad` | audio (Pi) | orquestador | 1 | no | al cambiar |
| `inmoov/servos/manual` | panel | animación (Pi) | 1 | no | calibración |
| `inmoov/servos/pose` | borde (Pi o laptop) | gemelo (servidor), panel | 0 | no | 25 Hz con salida `gemelo`; 5 Hz con salida `serial` |
| `inmoov/pi/salud` | Pi | panel | 0 | no | 1 Hz |

## Esquemas
```json
// inmoov/vision/caras
{"v":1,"t":1764000000000,"caras":[
  {"track":7,"x":0.12,"y":-0.05,"ancho":0.18,"dist_m":1.1,"conf":0.91}
]}

// inmoov/estado
{"v":1,"t":1764000000000,"estado":"pensando"}   // reposo | atencion | escuchando | pensando | hablando

// inmoov/mirada/objetivo
{"v":1,"t":1764000000000,"x":0.12,"y":-0.05,"dist_m":1.1}

// inmoov/expresion
{"v":1,"t":1764000000000,"nombre":"pensando","intensidad":0.8,"ms":1500}

// inmoov/voz/reproducir
{"v":1,"t":1764000000000,"id":42,"url":"http://hp-node-01:8080/voz/42.wav","texto":"Hola, Camila."}

// inmoov/voz/terminado
{"v":1,"t":1764000000000,"id":42}

// inmoov/audio/vad
{"v":1,"t":1764000000000,"hablando":true}

// inmoov/servos/manual
{"v":1,"t":1764000000000,"servo":"mandibula","grados":95}

// inmoov/servos/pose  (propuesta, ADR-0012): grados por servo, nombres de config/servos.yaml
{"v":1,"t":1764000000000,"grados":{"mandibula":95,"parpado_der_sup":40,"cuello_giro":90}}

// inmoov/pi/salud
{"v":1,"t":1764000000000,"temp_c":61.5,"cpu":0.43,"ram_libre_mb":512,"fps":9.5}
```

Lo que **no** va por MQTT: el audio. Las frases grabadas van por `POST /frase` al orquestador, y las respuestas se bajan con `GET` desde la URL que llega en `inmoov/voz/reproducir`. *Si se acepta Pipecat ([ADR-0007](../decisiones/0007-voz-y-conversacion.md)), el audio va continuo por WebSocket y estos temas de voz se rehacen.* El [simulador](simulador.md) ([ADR-0013](../decisiones/0013-simulador-en-el-navegador.md)) ya trabaja así: `inmoov/voz/*` e `inmoov/audio/vad` no se usan, el audio y el texto van por `/ws/voz`, y el avance del turno sale por `inmoov/estado`.

Relacionado: [ADR-0003](../decisiones/0003-mensajeria.md) · [orquestador](orquestador.md) · Up: [especificaciones](README.md)
