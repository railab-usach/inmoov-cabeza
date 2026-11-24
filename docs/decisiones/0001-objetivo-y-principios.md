---
title: "ADR-0001: objetivo y principios de diseño"
date: 2026-11-24
estado: propuesta
tags: [adr, objetivo]
---
# ADR-0001: objetivo y principios de diseño

- **Estado:** propuesta
- **Propone:** Camilo
- **Validado por:** —
- **Evidencia:** chat del equipo (13–23 nov); arquitectura v2 del 19 nov.

## Contexto
**Objetivo:** humanizar la cabeza del InMoov (i2Head, 20 servos) y darle inteligencia artificial y conocimiento, hasta donde lo permita el hardware del lab. No hay fecha fija: se avanza por etapas y todo queda documentado. Además, el lab quiere algo vistoso para conseguir apoyo de la universidad o de empresas.

Hardware disponible:
- Raspberry Pi 3B de 1 GB (prestada por Camilo).
- Arduino Uno y dos PCA9685.
- `hp-node-01`: Xeon sin AVX2 y sin GPU útil.
- Cuando una etapa lo pida, la GTX 1060 de norea-node.

## Principios
1. **Lo que más humaniza no es la IA.** Parpadear, mirar a quien habla y mover la boca al ritmo de la voz se nota más que una respuesta inteligente, y casi no gasta cómputo. Por eso va primero.
2. **Los lazos rápidos no cruzan la red.** Lo que debe responder en menos de 100 ms (servos, boca, seguir una cara) corre en la cabeza. La red lleva solo eventos y turnos de conversación.
3. **Todo se puede cambiar por configuración.** Qué equipo corre el LLM, qué modelo y qué voz se definen en variables, no en el código.
4. **Cada parte se prueba sola.** Las piezas conversan por contratos fijos ([MQTT](../especificaciones/contrato-mqtt.md) y `servos.yaml`), así que cada una se prueba con datos falsos, sin esperar a las demás.
5. **Nada se mantiene porque ya estaba hecho.** Lo existente pasa por un ADR igual que lo nuevo.

## Opciones de orden de trabajo
| Opción | A favor | En contra |
|---|---|---|
| IA primero (conversación) | Lo que el equipo ya empezó | Sin cara viva, una voz saliendo de un robot quieto se ve poco humana |
| Vida primero, IA después ([etapas](../etapas.md)) | Resultado vistoso pronto, con poco cómputo; enseña control y servos | Deja la conversación para la etapa 3 |

## Decisión
Etapas **E0 Base → E1 Vida → E2 Mirada → E3 Voz → E4 Memoria**, cortadas en retos que cada integrante toma libremente ([etapas](../etapas.md)).

## Cómo se valida
Al cerrar E1, se muestra la cabeza a cinco personas ajenas al proyecto y se les pregunta si «parece viva», antes y después de activar el parpadeo y los microgestos.

Relacionado: [etapas](../etapas.md) · [índice](README.md)
