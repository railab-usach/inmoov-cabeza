---
title: "ADR-0011: la mirada se cierra en la Pi"
date: 2026-11-26
estado: propuesta
tags: [adr, arquitectura, tiempo-real, red]
---
# ADR-0011: la mirada se cierra en la Pi

- **Estado:** propuesta
- **Propone:** Camilo (revisión de arquitectura y requisitos del 26 nov 2026; corregida el mismo día)
- **Validado por:** —
- **Evidencia:** [ADR-0001](0001-objetivo-y-principios.md), principio 2; la [especificación del orquestador](../especificaciones/orquestador.md), que corre en `hp-node-01` y publica `inmoov/mirada/objetivo` a 10 Hz; el ping a `hp-node-01` desde fuera del lab, que va por un relay de Tailscale con unos 195 ms de ida y vuelta ([ADR-0002 del servidor](https://github.com/railab-usach/railab-servidor/blob/main/docs/decisiones/0002-red-tailscale.md)).

## Contexto
**El servidor es una pieza fija del robot.** Está siempre encendido en el lab, y la cabeza lo alcanza por Tailscale desde donde esté: en el lab, en una feria o en pruebas contra norea-node mientras siga fuera del lab. Esa es la gracia de la API estándar ([ADR-0004 del servidor](https://github.com/railab-usach/railab-servidor/blob/main/docs/decisiones/0004-servidor-llm.md)): cambiar de equipo es cambiar `LLM_BASE_URL`. Sin servidor no hay conversación ni memoria.

Lo que no tolera la red es la **latencia de los lazos rápidos**. El principio 2 dice que lo que debe responder en menos de 100 ms no cruza la red, pero en el diseño actual la mirada sí la cruza: la Pi detecta la cara, la manda al orquestador en el servidor, y el orquestador le devuelve a la Pi hacia dónde mirar, 10 veces por segundo. Dentro del lab son unos milisegundos. Desde una feria, o con el servidor lejos, cada vuelta por el relay suma unos 195 ms, y los ojos siguen a la persona con atraso.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| A. La mirada se decide en el orquestador del servidor (diseño actual) | Una sola máquina de estados; más fácil de ver en el panel | Rompe el principio 2: fuera del lab, la mirada llega con unos 0,2 s de atraso |
| **B. La Pi cierra los lazos rápidos (parpadeo, mirada, reposo y atención); el servidor maneja lo lento (turno de voz, expresión según lo que dice, memoria)** | Cumple el principio 2 desde cualquier lugar; menos tráfico por la red; la conversación sigue igual por Tailscale | La máquina de estados queda repartida en dos equipos y hay que definir bien la frontera |
| C. Un broker MQTT también en la Pi, con puente al del servidor | Cada módulo de la Pi sigue usando MQTT | Otro servicio en 1 GB de RAM; dos brokers que configurar y depurar |

## Decisión propuesta
**Opción B.**
- En la Pi corre un solo programa, el **borde**, con la cámara, la detección de caras, la animación (parpadeo, microgestos, expresiones), la mirada y los estados `reposo` y `atencion`. Sus partes se hablan dentro del mismo proceso, sin red.
- El servidor, siempre encendido y alcanzado por Tailscale, maneja el turno de voz (`escuchando`, `pensando`, `hablando`, con Pipecat, [ADR-0007](0007-voz-y-conversacion.md)) y la memoria. Le pide expresiones a la Pi por MQTT (`inmoov/expresion`), y la Pi le avisa por MQTT cuando cambia su estado y a quién está mirando.
- Si la red se corta un rato (por ejemplo, el Wi-Fi de un recinto), la cabeza no se congela: sigue parpadeando y mirando, y reintenta sola hasta reconectarse. Solo la conversación espera a que vuelva la red.

## Cómo se valida
1. En la Pi, el tiempo desde que se captura un cuadro hasta que sale la orden a los ojos es menor a 100 ms ([RNF-02](../requisitos.md#rnf-02-movimiento-sin-tirones)).
2. Con la red cortada 2 minutos, la cabeza sigue parpadeando y mirando, y al volver la red conversa de nuevo sin reiniciar nada ([RNF-03](../requisitos.md#rnf-03-si-se-corta-la-red-no-se-congela)).

## Consecuencias
- La [especificación del orquestador](../especificaciones/orquestador.md) se divide: `reposo` y `atencion` pasan al borde, y el turno de voz queda en el servidor. Se reescribe antes del hito H4.
- En el [contrato MQTT](../especificaciones/contrato-mqtt.md), `inmoov/vision/caras` y `inmoov/mirada/objetivo` dejan de ser necesarios para mirar. Se pueden seguir publicando a 2 Hz para el panel.
- Hay que medir la RAM de la Pi con el borde completo ([RNF-04](../requisitos.md#rnf-04-la-pi-no-se-ahoga)).

Relacionado: [ADR-0001](0001-objetivo-y-principios.md) · [requisitos](../requisitos.md) · [índice](README.md)
