---
title: "M-01: pasar los servos del cuello al segundo PCA9685"
date: 2026-11-26
tags: [mision, hardware, servos]
nivel: tecnico
---
# M-01: pasar los servos del cuello al segundo PCA9685

**Objetivo:** los 4 servos del cuello hoy van directo a pines del Uno. Hay que pasarlos al segundo PCA9685 (dirección `0x41`) para que los 20 servos queden en el mismo bus I2C ([ADR-0006](../decisiones/0006-control-de-servos.md)).
**Tiempo:** ~1 h · ★

## Diagrama
```mermaid
flowchart LR
  F["Fuente servos 5-6 V"] -->|V+| A["PCA 0x40 · cara (ya conectado)"]
  F -->|V+| B["PCA 0x41 · cuello (nuevo)"]
  U["Arduino Uno"] -->|"5V · GND · A4 SDA · A5 SCL"| A
  A -->|"VCC · GND · SDA · SCL (cadena)"| B
  B -->|"canal 0"| S1["01 cuello izq (hoy pin 10)"]
  B -->|"canal 1"| S2["02 cuello der (hoy pin 6)"]
  B -->|"canal 2"| S3["03 cuello adelante (hoy pin 9)"]
  B -->|"canal 3"| S4["20 giro (hoy pin 5)"]
  F -. "GND común" .- U
```

| Servo | Hoy | Pasa a |
|---|---|---|
| 01 cuello izquierdo | Uno pin 10 | PCA 0x41 canal 0 |
| 02 cuello derecho | Uno pin 6 | PCA 0x41 canal 1 |
| 03 cuello adelante | Uno pin 9 | PCA 0x41 canal 2 |
| 20 giro del cuello | Uno pin 5 | PCA 0x41 canal 3 |

El segundo PCA es el que quedaba en el lab de otro proyecto en desuso (lo autorizó Vicente).

## Ojo
- Puente **A0 soldado** en el PCA del cuello → `0x41`. El de la cara queda en `0x40`.
- V+ de los PCA solo desde la fuente, nunca desde el 5V del Uno. Condensador de 1000 µF en el V+ del PCA nuevo.
- Respeta el orden del conector del servo en el PCA (GND, V+, señal). Todo con la fuente desenchufada.

## Verificación
`i2c_scanner` (repo `pendulo-pid`, `firmware/i2c_scanner`) a 115200 baudios debe mostrar `0x40`, `0x41` y `0x70`.

## Entrega
En el [issue #1](https://github.com/railab-usach/inmoov-cabeza/issues/1): foto del cableado y captura del escáner.

Up: [misiones](README.md)
