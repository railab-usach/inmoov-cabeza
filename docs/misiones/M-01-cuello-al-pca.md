---
title: "M-01: pasar los servos del cuello al segundo PCA9685"
date: 2026-11-26
tags: [mision, hardware, servos]
nivel: tecnico
---
# M-01: pasar los servos del cuello al segundo PCA9685

**Objetivo:** los 4 servos del cuello hoy van directo a pines del Uno. Hay que pasarlos al segundo PCA9685 (dirección `0x41`) para que los 20 servos queden en el mismo bus I2C ([ADR-0006](../decisiones/0006-control-de-servos.md)).
**Para qué:** hito H1 de la [hoja de ruta](../hoja-de-ruta.md). Cumple los puntos 1 a 3 de [RNF-01](../requisitos.md#rnf-01-cableado-seguro). Desbloquea M-02 y la medición de RAM del firmware (M-03).
**Tiempo:** ~1,5 h · ★ · 1 o 2 personas

## Antes de empezar
- **Avísale a Vicente.** Al terminar, MyRobotLab deja de mover el cuello: sus servos ya no están en los pines del Uno. Además, cargar el sketch de prueba borra el firmware de MyRobotLab que tiene el Uno (MRLComm; que hoy lo tenga está **no verificado**). Si hay una demo con MyRobotLab pronto, esta misión espera.
- Para volver a MyRobotLab después: se le carga de nuevo MRLComm y se configura el cuello como un segundo controlador de 16 canales en la dirección `0x41` (**no verificado** en la versión que usan).

## Materiales
| Qué | Cuántos | Nota |
|---|---|---|
| PCA9685 del lab (el de un proyecto en desuso, autorizado por Vicente) | 1 | Será el `0x41` |
| Condensador electrolítico de 1000 µF, 10 V o más | 1 | Para el V+ del PCA nuevo |
| Cables Dupont hembra-hembra | 4 | Para encadenar los PCA |
| Cautín y estaño | — | Para el puente A0 |
| Multímetro | 1 | Para revisar cortos y voltajes |
| Notebook con Arduino IDE | 1 | Con la librería «Adafruit PWM Servo Driver Library» |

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

## Seguridad
- Todo el cableado se hace con **la fuente y el USB desenchufados**.
- El V+ de los PCA sale solo de la fuente, nunca del pin de 5 V del Uno.
- Al encender la fuente por primera vez, sujeta la cabeza con la mano: un servo que recibe su primer pulso salta de golpe a esa posición.
- Si algo se calienta o huele a quemado, desenchufa la fuente al tiro y avisa en el issue.

## Pasos
1. Desenchufa la fuente de los servos y el USB del Uno.
2. Suelda **solo el puente A0** del PCA nuevo. Así su dirección pasa a `0x41`; el de la cara sigue en `0x40`.
3. Encadena el PCA nuevo al de la cara con 4 cables: VCC con VCC, GND con GND, SDA con SDA y SCL con SCL.
4. Lleva V+ y GND de la fuente al borne del PCA nuevo.
5. Pon el condensador de 1000 µF en el V+ del PCA nuevo. La franja del condensador (−) va a GND.
6. Saca los 4 conectores del cuello de los pines del Uno y ponlos en los canales 0 a 3 del PCA nuevo, según la tabla. El cable de señal (naranjo o amarillo) va en la fila PWM; el rojo, en V+, y el café o negro, en GND.
7. Con el multímetro en continuidad, revisa que **no** haya corto entre V+ y GND del PCA nuevo.

## Verificación
1. Conecta el USB del Uno al notebook, todavía con la fuente desenchufada.
2. Carga el sketch [`firmware/prueba_cuello`](../../firmware/prueba_cuello/prueba_cuello.ino) con Arduino IDE.
3. Abre el monitor serial a 115200 baudios, con fin de línea «Nueva línea».
4. Escribe `e`. Deben aparecer `0x40`, `0x41` y `0x70`. (`0x70` es una dirección que los dos PCA comparten para recibir órdenes a la vez; que aparezca es normal.)
5. Enchufa la fuente de los servos y sujeta la cabeza.
6. Escribe `0`. Debe moverse **solo** el servo 01 (cuello izquierdo): 5° y vuelta. Repite con `1`, `2` y `3`, y comprueba que cada número mueve el servo de la tabla.
7. Escribe `n` para dejar el cuello en 90°. Al terminar, desenchufa la fuente antes que el USB, sujetando la cabeza.

## Si algo falla
| Qué ves | Qué revisar |
|---|---|
| El escáner no muestra nada | SDA en A4, SCL en A5, VCC y GND del primer PCA |
| Aparece `0x40` pero no `0x41` | El puente A0 no quedó soldado, o la cadena no lleva VCC, SDA o SCL al PCA nuevo |
| Se mueve otro servo | Los conectores quedaron en otro canal: corrígelos según la tabla |
| El servo vibra o no se mueve | Con el multímetro, entre V+ y GND del PCA nuevo debe haber 5 a 6 V; revisa la tierra común con el Uno |
| La cabeza cae al desenchufar la fuente | Es normal: sin energía, los servos no sostienen. Sujétala siempre al apagar |

Si después de revisar la tabla sigue sin funcionar, para y comenta en el issue con una foto.

## Entrega
En el [issue #1](https://github.com/railab-usach/inmoov-cabeza/issues/1):
- Foto del cableado, con los dos PCA a la vista.
- Captura del escáner con `0x40`, `0x41` y `0x70`.
- Una línea por servo, con el canal y el servo que se movió (o un video corto de los 4).

Up: [misiones](README.md)
