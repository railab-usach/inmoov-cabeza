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
cd borde && uv sync && uv run pytest                     # 26 pruebas
uv run python herramientas/contar_parpadeos.py --host <broker> --segundos 63 --salida mqtt.json
MQTT_HOST=<broker> uv run python -m inmoov_borde --duracion 60 --salida gemelo --informe borde.json
uv run python -m inmoov_borde --duracion 60 --salida nula --informe nula.json
```
El contador de ROS es un script temporal (se suscribe a `/joint_states` y cuenta cuándo `parpado_der_sup` pasa de la mitad de su recorrido); no quedó en el repo.

## Lo que no se pudo ver
- **No hay captura de video.** El navegador integrado de Claude no logró conectarse al WebSocket del visor (`foxglove_bridge` registró «handshake failed»). Por eso el movimiento se verificó con los dos contadores. Hay que mirarlo a ojo en `http://hp-node-01:8091` mientras corre el mezclador.
- **Hacia dónde cierra cada párpado** en el gemelo y en la cabeza real: pendiente del issue #4. El código asume que el superior cierra hacia `min`.

## Qué sigue
1. Mirar el parpadeo en el visor y, si el párpado abre en vez de cerrar, invertir el signo en `ParamParpadeo.cierre`.
2. Medir CPU y RAM en la Pi 3B.
3. E1-5: conectar `inmoov/expresion` a la capa `Expresion`.

Relacionado: [especificación](../especificaciones/animacion-en-reposo.md) · [estado del arte](../estado-del-arte/animacion-en-reposo.md) · Up: [bitácora](README.md)
