---
title: "M-01: montar el bus de servos"
date: 2026-11-26
tags: [mision, hardware, servos]
nivel: tecnico
---
# M-01: montar el bus de servos

**Objetivo:** dejar armado y probado el bus que mueve los 20 servos: fuente, dos PCA9685 y el Arduino Uno, **todavía sin servos conectados**.
**Por qué importa:** si la alimentación o las direcciones quedan mal, el primer servo que se mueva puede quemarse o romper una pieza impresa. Probar el bus vacío primero evita eso.
**Tiempo:** unas 2 h · **Dificultad:** ★ · **Personas:** 1 o 2
**Decisiones que sigue:** [ADR-0006](../decisiones/0006-control-de-servos.md), [hardware](../hardware/README.md)

## Materiales
| Qué | Cuántos | Dónde está |
|---|---|---|
| PCA9685 (16 canales) | 2 (uno es de Camilo) | caja del InMoov |
| Arduino Uno R3 y su cable USB | 1 | caja del InMoov |
| Fuente de 5 a 6 V, 10 A como mínimo | 1 | la presta un compañero (preguntar en el grupo) |
| Condensador electrolítico de 1000 µF, 16 V o más | 2 | cajas de componentes |
| Cables dupont hembra-macho | 8 | cajas de componentes |
| Cable grueso (18 AWG o más) rojo y negro | 1 m | cajas de componentes |
| Cautín y estaño | 1 | mesón |
| Multímetro | 1 | mesón |

## Seguridad
- Todo el cableado se hace con la fuente **desenchufada**.
- Los servos **nunca** se alimentan desde el pin 5V del Uno ni desde la Pi: sacan más corriente de la que esos pines soportan y reinician o queman la placa.
- El condensador tiene polaridad: la pata más corta (franja blanca) va a negativo (GND). Al revés puede reventar.

## Diagrama
```mermaid
flowchart LR
  F["Fuente 5-6 V"] -->|"V+ grueso"| P40["PCA9685 0x40 · cara"]
  F -->|"V+ grueso"| P41["PCA9685 0x41 · cuello"]
  U["Arduino Uno"] -->|"5V · GND · SDA A4 · SCL A5"| P40
  P40 -->|"cadena I2C: VCC · GND · SDA · SCL"| P41
  U -->|USB| PC["Notebook (después la Pi)"]
  F -. "GND común" .- U
```
- La **lógica** de los PCA (pin VCC) sale del 5V del Uno: consume muy poco.
- La **potencia** de los servos (borne V+) sale solo de la fuente.
- Los GND de la fuente, de los dos PCA y del Uno van unidos.
- El Uno se conecta a la Pi por USB: no hay problema de voltajes entre la Pi (3,3 V) y el Uno (5 V), porque el USB lo resuelve. Si el Uno se cambia por un ESP32 (3,3 V), los PCA funcionan igual con 3,3 V de lógica.

## Pasos
1. **Dirección del segundo PCA.** En el PCA del cuello, une con estaño el puente `A0`. Así queda en la dirección `0x41`; el de la cara se deja sin tocar (`0x40`).
2. **Condensadores.** Suelda uno de 1000 µF en el espacio que trae cada PCA junto al borne V+ (o atornillado al borne), respetando la polaridad.
3. **Potencia.** Con cable grueso, lleva el + de la fuente al borne V+ de cada PCA y el − al GND de cada borne.
4. **Lógica e I2C.** Conecta el Uno al primer PCA: 5V→VCC, GND→GND, A4→SDA, A5→SCL. Conecta el segundo PCA al primero por el conector del otro lado (VCC, GND, SDA, SCL).
5. **Tierra común.** Verifica con el multímetro, en modo continuidad, que hay continuidad entre el GND del Uno y el − de la fuente.

## Verificación
1. **Sin fuente**, conecta el Uno al notebook por USB y carga `i2c_scanner` (está en el repo `pendulo-pid`, carpeta `firmware/i2c_scanner`). En el Monitor Serie (115200 baudios) deben aparecer **`0x40`, `0x41` y `0x70`**. La `0x70` es la dirección que los PCA comparten para órdenes a todos a la vez; es normal.
2. Enchufa la fuente. Con el multímetro mide entre V+ y GND de cada PCA: debe marcar lo mismo que la fuente (±0,2 V).
3. Desenchufa la fuente y repite el escáner: debe seguir mostrando las mismas direcciones.

## Si algo falla
| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| El escáner no encuentra nada | SDA y SCL cruzados, o falta GND | Revisa A4→SDA y A5→SCL |
| Aparece solo `0x40` | El puente A0 del segundo no quedó soldado, o falta la cadena I2C | Revisa con lupa; mide continuidad en A0 |
| Aparecen dos veces la misma dirección o direcciones raras | Los dos PCA quedaron con A0 soldado | Desuelda uno |
| El Uno se reinicia al enchufar la fuente | Hay potencia entrando por el 5V del Uno | Desenchufa todo y revisa que V+ no toque VCC |
Si algo se calienta o huele a quemado: desenchufa la fuente al tiro y avisa en el grupo antes de seguir.

## Entrega
Como comentario en el issue de la misión M-01:
- Una foto del montaje.
- Una captura del escáner con las direcciones.
- El voltaje medido en cada V+.

Con esto queda lista la base para calibrar los servos ([E1-2](../etapas.md)).

Up: [misiones](README.md)
