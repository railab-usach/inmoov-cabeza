---
title: "Mezclador de animación en reposo probado en el gemelo"
date: 2026-12-18
tags: [bitacora, animacion, gemelo, E1-4]
---
# 18 dic 2026 · Mezclador de animación en reposo (E1-4) en el gemelo

**Resultado:** el gemelo parpadea, mueve los ojos y «respira» solo durante 60 s. Hubo **13 parpadeos a intervalos irregulares**, dentro de los 10–20 de [RF-03.1](../requisitos.md#rf-03-parecer-vivo-en-reposo). El lazo de animación corre entero en el equipo del borde; el servidor solo recibe la pose y la dibuja.

```mermaid
flowchart LR
  B["Borde (Mac, en lugar de la Pi)<br/>mezclador 50 Hz"] -->|"inmoov/servos/pose 25 Hz"| M["Mosquitto del gemelo"]
  M --> C1["Contador 1: herramientas/contar_parpadeos.py<br/>(escucha MQTT)"]
  M --> P["Puente → /joint_states"] --> C2["Contador 2: dentro del contenedor ROS"]
  B --> C3["Contador 3: informe del propio mezclador"]
```

## Qué se midió
| Medida | Valor | Cómo |
|---|---|---|
| Parpadeos en 60 s | **13** en los tres contadores | Mezclador, suscriptor MQTT y suscriptor de `/joint_states` en ROS |
| Intervalo medio y variación | 4,62 s; coeficiente de variación 0,64 | Contador MQTT (un metrónomo daría 0) |
| Poses recibidas | 23,8 por segundo por MQTT; 24,6 por segundo en `/joint_states` | Contadores 1 y 2 |
| Sacadas de fijación | 53 en 60 s | Informe del mezclador |
| Párpado en el gemelo | se mueve hasta −0,349 rad (−20°) en la pieza | Contador 2 |
| CPU del proceso | 1,2 % de un núcleo con MQTT; 0,8 % sin red | `time.process_time()` / tiempo real, en un MacBook Air (Apple Silicon) |
| RAM máxima | 50 MB con MQTT; 44 MB sin red | `ru_maxrss` en macOS |
| Ritmo del lazo | 50,0 Hz; atraso máximo 0 ms sin red y 34 ms con MQTT | Informe del mezclador |

**En la Pi 3B: no verificado.** Un Cortex-A53 es varias veces más lento que el Mac, así que se espera más CPU, pero lejos del 80 % de [RNF-04](../requisitos.md#rnf-04-la-pi-no-se-ahoga). Se mide con `--salida nula` en la Pi.

## Comandos
```bash
cd borde && uv sync && uv run pytest                     # 29 de animación (37 en total con la mirada)
uv run python herramientas/contar_parpadeos.py --host <broker> --segundos 63 --salida mqtt.json
MQTT_HOST=<broker> uv run python -m inmoov_borde --duracion 60 --salida gemelo --informe borde.json
uv run python -m inmoov_borde --duracion 60 --salida nula --informe nula.json
```
El contador de ROS es un script temporal (se suscribe a `/joint_states` y cuenta cuándo `parpado_der_sup` pasa de la mitad de su recorrido); no quedó en el repo.

## Segunda revisión (18 dic): tres errores corregidos y verificación en video
Se revisó todo de nuevo, esta vez **mirando el gemelo** (el visor se abrió por un túnel SSH a `localhost`; directo a la IP del servidor, el navegador integrado no conectaba). Aparecieron tres errores que los contadores no podían ver:

| Error | Cómo se vio | Arreglo |
|---|---|---|
| Los párpados inferiores **se abrían** al parpadear (iban a +0,5) | Con el superior en −1 y el inferior en −0,5 queda una rendija con la pupila a la vista; con los cuatro en `max`, el ojo queda abierto entero | Los cuatro cierran hacia `min` (−1) |
| Los pistones laterales del cuello iban iguales y **se anulaban** | Con 0,8 y 0,8 la cabeza no se mueve; con 0,8 y −0,8 se ladea | Van opuestos (`cuello_izq` = +lado, `cuello_der` = −lado) |
| La apertura duraba 300 ms: el ojo quedaba 97 % abierto a los ~418 ms, no a los 299 ms de Kwon 2013 | Comparando con el texto completo del paper | Apertura de 160 ms: 97 % a los ~302 ms |

Además se corrigió el estado del arte: el `blink()` de MyRobotLab no mueve los párpados (llama a `moveToBlocking(180, 180)`, que en esa clase es cuello y giro), y cinco citas quedaron con el título o el autor exactos de Crossref.

**Cuarto contador, en video.** Se grabó el visor 66 s (WebM, 11,5 cuadros por segundo) mientras el mezclador corría 60 s con la semilla 11, y se midió en cada cuadro cuánto blanco del ojo y pupila se ve. Un parpadeo baja esa medida a 0,18–0,53 de lo normal; un movimiento de mirada, a 0,71–0,80 como mucho.

| Contador | Parpadeos | Nota |
|---|---|---|
| Informe del mezclador | 16 | Dos dobles (separados 0,4 s), a propósito: 5 % de los parpadeos |
| MQTT | 16 | 23,4 poses por segundo; intervalo medio 3,75 s; variación 0,63 |
| Video | 16 | Con cualquier umbral entre 0,55 y 0,70; cada parpadeo cae a 0,13 s o menos de su par del informe (un cuadro dura 87 ms). Con umbral 0,80 salen 18: dos falsos por una mirada |

La grabación y el contador de video son scripts temporales (graban el lienzo del visor con `MediaRecorder` y miden con OpenCV); no quedaron en el repo porque dependen de la posición de la cámara del visor.

## Lo que falta ver
- **La cabeza real:** sentido de cada párpado y topes (issue #4) y de los pistones (issue #6). En el gemelo ya está visto.

## Qué sigue
1. Medir CPU y RAM en la Pi 3B.
2. E1-5: conectar `inmoov/expresion` a la capa `Expresion`.
3. E2-2: la mirada (ojos primero, cuello después) ya tiene código y pruebas; falta conectarla a la cámara.

Relacionado: [especificación](../especificaciones/animacion-en-reposo.md) · [estado del arte](../estado-del-arte/animacion-en-reposo.md) · Up: [bitácora](README.md)
