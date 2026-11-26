---
title: "ADR-0011: la cabeza funciona sola, sin servidor"
date: 2026-11-26
estado: propuesta
tags: [adr, arquitectura, feria, tiempo-real]
---
# ADR-0011: la cabeza funciona sola, sin servidor

- **Estado:** propuesta
- **Propone:** Camilo (revisión de arquitectura y requisitos del 26 nov 2026)
- **Validado por:** —
- **Evidencia:** [ADR-0001](0001-objetivo-y-principios.md), principio 2; la [especificación del orquestador](../especificaciones/orquestador.md), que corre en `hp-node-01` y publica `inmoov/mirada/objetivo` a 10 Hz; el ping a `hp-node-01` desde fuera del lab, que va por un relay con unos 195 ms ([ADR-0002 del servidor](https://github.com/railab-usach/railab-servidor/blob/main/docs/decisiones/0002-red-tailscale.md)); las ferias son fuera del lab (el lab ya tuvo stand en COCIM 2026).

## Contexto
El principio 2 dice que lo que debe responder en menos de 100 ms no cruza la red. Pero en el diseño actual la mirada sí la cruza: la Pi detecta la cara, la manda al orquestador en el servidor, y el orquestador le devuelve a la Pi hacia dónde mirar. En el lab eso suma unos milisegundos. En una feria, el servidor se queda en el lab y la Pi lo alcanza por internet: con unos 195 ms por cada ida y vuelta, más el Wi-Fi del recinto, los ojos llegarían tarde, y si se cae la red la cabeza se queda quieta.

La demo más segura para una feria es la que no necesita servidor: parpadear, mirar a quien se acerca y poner atención (hitos H3 y H4 de la [hoja de ruta](../hoja-de-ruta.md)). La conversación sí necesita al servidor, porque el modelo de lenguaje no cabe en la Pi.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| A. Todo el estado del robot en el orquestador del servidor (diseño actual) | Una sola máquina de estados; más fácil de ver en el panel | Rompe el principio 2; sin red, la cabeza no mira ni pone atención |
| **B. La Pi maneja sola la vida, la mirada y la atención; el servidor, solo la conversación y la memoria** | Cumple el principio 2; la demo de feria no depende de la red; menos tráfico | La máquina de estados queda repartida en dos equipos y hay que definir bien la frontera |
| C. Un broker MQTT también en la Pi, con puente al del servidor | Cada módulo de la Pi sigue usando MQTT | Otro servicio en 1 GB de RAM; dos brokers que configurar y depurar |

## Decisión propuesta
**Opción B.**
- En la Pi corre un solo programa, el **borde**, con la cámara, la detección de caras, la animación (parpadeo, microgestos, expresiones), la mirada y los estados `reposo` y `atencion`. Sus partes se hablan dentro del mismo proceso, sin red.
- El servidor maneja el turno de voz (`escuchando`, `pensando`, `hablando`, con Pipecat, [ADR-0007](0007-voz-y-conversacion.md)) y la memoria. Le pide expresiones a la Pi por MQTT (`inmoov/expresion`), y la Pi le avisa por MQTT cuando cambia su estado y a quién está mirando.
- Si el broker no responde, el borde sigue funcionando, anota el corte en su registro y reintenta solo.

## Cómo se valida
Con el cable de red de la Pi desconectado durante 10 minutos, la cabeza sigue parpadeando y sigue a una persona que se le acerca. Al reconectar, vuelve a publicar en MQTT sin reiniciar nada ([RNF-03](../requisitos.md#rnf-03-funciona-sin-servidor)).

## Consecuencias
- La [especificación del orquestador](../especificaciones/orquestador.md) se divide: `reposo` y `atencion` pasan al borde, y el turno de voz queda en el servidor. Se reescribe antes del hito H4.
- En el [contrato MQTT](../especificaciones/contrato-mqtt.md), `inmoov/vision/caras` y `inmoov/mirada/objetivo` dejan de ser necesarios para mirar. Se pueden seguir publicando a 2 Hz para el panel.
- Hay que medir la RAM de la Pi con el borde completo ([RNF-04](../requisitos.md#rnf-04-la-pi-no-se-ahoga)).

Relacionado: [ADR-0001](0001-objetivo-y-principios.md) · [requisitos](../requisitos.md) · [índice](README.md)
