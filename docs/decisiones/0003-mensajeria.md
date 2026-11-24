---
title: "ADR-0003: cómo se comunican las partes"
date: 2026-11-24
estado: propuesta
tags: [adr, red, mqtt]
---
# ADR-0003: cómo se comunican las partes

- **Estado:** propuesta
- **Propone:** Camilo (auditoría del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** foto del 16 nov. La Pi manda `POST /vision-event` con `requests` a una IP escrita en el código, puerto 5000; el registro muestra decenas de «Max retries exceeded… timed out». Esa IP ya no existe en la tailnet al 24 nov. El cerebro v7 que está en `hp-node-01` (leído el 24 nov) sigue igual: recibe por HTTP en el puerto 5000 y le escribe a `hp-voz-01` por su IP, escrita en el código ([ADR-0007](0007-voz-y-conversacion.md)).

## Contexto
Hoy, la visión le avisa al servidor con HTTP, de punto a punto: la Pi tiene que saber la IP de quien escucha, y si ese equipo está apagado, el evento se pierde y la Pi llena su registro de errores. Vienen más piezas que necesitan los mismos eventos: el orquestador, el panel y la mirada.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| HTTP de punto a punto (hoy) | Fácil de entender | Cada emisor debe conocer a cada receptor; si el receptor está caído, el evento se pierde |
| MQTT (Mosquitto 2.x + paho-mqtt 2.2.0) | Publicar y suscribir: quien publica no sabe quién escucha; mensajes chicos; se depura con `mosquitto_sub`; funciona sobre Tailscale | Un servicio más (el broker) |
| ROS 2 | Estándar de la robótica; se aprende algo que sirve afuera | Pesado para la Pi de 1 GB; curva alta para quien recién llega |
| ZeroMQ | Rápido, sin broker | Hay que inventar el patrón de descubrimiento; menos didáctico |
| Zenoh 1.10.2 | Sin broker; puentes a MQTT y ROS 2; middleware alternativo de ROS 2 | Menos material para aprender; para eventos chicos no aporta frente a MQTT. Es el camino si se integra ROS 2 |

## Decisión
- **MQTT** para eventos y órdenes, con un broker Mosquitto en `hp-node-01`.
- **HTTP** solo para mover archivos de audio. *Si se acepta Pipecat ([ADR-0007](0007-voz-y-conversacion.md)), el audio va continuo por WebSocket y este punto se ajusta.*
- Los nombres de los equipos van por MagicDNS (`hp-node-01`) y se leen de la [configuración](../especificaciones/configuracion.md); no se escriben IPs en el código.
- Si más adelante se quiere ROS 2, se conecta con un puente MQTT↔ROS 2 en el servidor.

## Cómo se valida
El tiempo de ida y vuelta de un mensaje Pi → servidor → Pi por MQTT, dentro del lab, debe ser menor a 20 ms (**meta, no verificado**). Se mide con `herramientas/ping_mqtt.py`.

Relacionado: [contrato MQTT](../especificaciones/contrato-mqtt.md) · [índice](README.md)
