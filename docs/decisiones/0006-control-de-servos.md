---
title: "ADR-0006: quién mueve los servos"
date: 2026-11-24
estado: propuesta
tags: [adr, servos, arduino, tiempo-real]
---
# ADR-0006: quién mueve los servos

- **Estado:** propuesta. **Revisa** lo que proponía la arquitectura v2 del 19 nov (que la Pi moviera los servos directo por I2C).
- **Propone:** Camilo (auditoría del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** documento «02 - Diagrama eléctrico» del equipo (19 nov). Hoy, MyRobotLab corre en un PC y mueve 16 servos en un PCA9685 (0x40) y 4 del cuello en pines del Arduino Uno. Hay un segundo PCA9685 del lab, de un proyecto en desuso, que Vicente autorizó usar (26 nov). La cabeza ya tiene servos, soporte y cuello; falta la silicona.

## Contexto
Para que la cara se vea viva, cada servo debe moverse suave, con velocidad limitada y a ritmo constante (50 veces por segundo). Linux no es un sistema de tiempo real: si la Pi 3B está ocupada con la cámara, el audio y la detección, el ciclo de animación puede atrasarse y el movimiento se ve a tirones (**no verificado**: hay que medirlo).

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| A. La Pi escribe en los dos PCA9685 por I2C (propuesta v2) | Una pieza menos; todo en Python | La animación compite por CPU con la visión; si la Pi se cuelga, los servos quedan donde estaban |
| B. **El Arduino mueve los dos PCA9685; la Pi le manda poses por serial** | Ciclo de 50 Hz fijo, sin sacudidas; seguro (si la Pi deja de hablar 1 s, vuelve a una pose neutra); libera CPU de la Pi; se aprende firmware y control | Hay que escribir y mantener un firmware en C++ |
| C. Seguir con MyRobotLab | Ya está documentado | Necesita un PC con Java; no se integra bien con el resto; esconde lo que se quiere aprender |

Carga del Arduino en la opción B: 20 servos × 50 Hz = 1000 escrituras I2C por segundo. A 400 kHz, eso usa cerca del 15 % del bus (**estimación, no verificado**). Guardar objetivo, posición y velocidad de 20 servos ocupa unos 240 bytes de los 2 KB de RAM del Uno.

## Decisión
**Opción B.** El Arduino es la capa de tiempo real:
- interpola hacia cada objetivo con velocidad máxima;
- respeta los límites de `servos.yaml`;
- tiene un *watchdog*: si no recibe nada en 1 s, vuelve a la pose neutra.

La Pi decide **qué** pose quiere (animación, mirada, boca) y el Arduino decide **cómo** llegar. MyRobotLab ya no hace falta: la calibración se hace con el mismo firmware desde un panel.

**Cómo se escribe el firmware** ([revisión de arquitectura](../revision-arquitectura.md), 24 nov): la interpolación no se programa desde cero. Se usa **ServoEasing 3.6.0**, que trae curvas de suavizado, mueve varios servos sincronizados y maneja PCA9685. Lo propio es el protocolo serial, los límites de `servos.yaml` y el *watchdog*. Si los 20 servos no caben en los 2 KB de RAM del Uno (**no verificado**), se pasa a un ESP32 sin cambiar el protocolo.

## Enlace Pi ↔ microcontrolador
Camilo siempre pensó la Pi conectada a un microcontrolador (Uno o ESP32), y la alimentación de los servos separada de la Pi.

| Enlace | A favor | En contra |
|---|---|---|
| **USB serial** | Un cable; ya viene en el Uno; no hay que adaptar voltajes; se depura con cualquier monitor serial | La Pi le da al Uno 5 V de lógica (unos 50 mA), nada más |
| I2C (la Pi como maestra, el Uno como esclavo) | Un bus para todo | La Pi usa 3,3 V y el Uno 5 V: hace falta un adaptador de nivel. El Uno tiene un solo bus I2C y no puede ser a la vez esclavo de la Pi y maestro de los PCA sin complicarse |
| UART por GPIO | Libera el USB | También necesita adaptador de nivel; no aporta frente al USB |

**Decisión del enlace:** USB serial a 115200 baudios. Si más adelante se cambia el Uno por un ESP32 (lógica de 3,3 V, dos buses I2C, más RAM y la opción de Wi-Fi), el protocolo serial no cambia y la Pi no se entera.

**Si el Uno no alcanza: un ESP32.** El plan B es una placa ESP32-WROOM DevKit ($8.990 a $9.990 en MCI; desde unos $1.100 en AliExpress, 24 nov 2026). **Una sola basta** para los dos PCA9685: los dos van en el mismo bus I2C con direcciones distintas (0x40 y 0x41), y el ESP32 tiene unos 520 KB de RAM, contra los 2 KB del Uno. ServoEasing funciona en ESP32. El PCA9685 acepta lógica de 3,3 V (su VCC va de 2,3 a 5,5 V según la hoja de datos de NXP), así que no hace falta adaptar niveles. Con dos ESP32 (por ejemplo, uno para la cara y otro para el cuello) se aísla una falla, pero se gasta otro puerto USB y hay que coordinar dos firmwares: no se recomienda mientras uno alcance.

**Puertos USB de la Pi 3B.** Tiene 4 puertos USB 2.0, que comparten un solo bus con la red cableada; en total, los aparatos USB pueden pedir hasta 1,2 A con la fuente oficial de 2,5 A (**no verificado** en esta Pi).

| Configuración | Puertos usados | Libres |
|---|---|---|
| Cámara + tarjeta de sonido (o micrófono USB) + Uno o ESP32 | 3 | 1 |
| Lo mismo con dos ESP32 | 4 | 0: no queda puerto para un teclado ni para depurar |
| Cámara + arreglo XVF3800 (micrófono y parlante en uno) + ESP32 | 3 | 1 |

El ancho de banda alcanza: el video MJPEG a 640×480 usa decenas de Mbit/s (**no verificado**), y el audio y el serial, casi nada.

**Alimentación separada:** los servos se alimentan de la fuente, por el borne V+ de cada PCA; **nunca** desde la Pi ni desde el pin de 5 V del Uno. El USB solo alimenta la lógica del Uno. Las tierras de la fuente, los PCA, el Uno y la Pi van unidas, porque la señal PWM necesita una referencia común. Así, aunque los servos tiren corriente de golpe, la Pi no se reinicia.

## Cómo se valida
Se registra el periodo real del ciclo con la Pi cargada (cámara y audio encendidos), en las opciones A y B. Si en A la desviación es menor a 2 ms, se reabre la decisión, porque A es más simple.

## Consecuencias
- El protocolo serial queda en la [especificación del firmware](../especificaciones/README.md).
- ServoEasing es GPL-3.0, así que la carpeta `firmware/` lleva esa licencia; el resto del repo sigue en MIT.
- Fuente de los servos: la de un compañero, mientras tanto; 6 V y al menos 10 A, con tierra común y 1000 µF en cada PCA (**no verificado** para el consumo real).

Relacionado: [servos.yaml](../../config/servos.yaml) · [hardware](../hardware/README.md) · [índice](README.md)
