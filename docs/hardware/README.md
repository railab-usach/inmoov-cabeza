---
title: Hardware de la cabeza
date: 2026-11-24
tags: [hardware, servos]
---
# Hardware de la cabeza

Fuentes: documentos del Drive del lab «01 - Modelos 3D» (18 nov 2026) y «02 - Diagrama eléctrico» (19 nov 2026).

## Estado (24 nov 2026)
- La cabeza (i2Head de InMoov) y el cuello están impresos, armados y con los servos puestos, sobre un soporte propio.
- Falta: la piel de silicona (ya hay silicona y molde), el iris pintado y la retina de acrílico.
- Hoy se controla con MyRobotLab desde un PC. El cambio propuesto está en [ADR-0006](../decisiones/0006-control-de-servos.md).
- Impresión: PETG Artillery gris o blanco, 30 % de relleno, 5 paredes, 10 capas de piso y techo.

## Qué cambió frente al InMoov original
| Pieza | Código | Cambio |
|---|---|---|
| PistonBaseSide | 42 | Modificada (2 unidades) |
| Soporte servo cuello | 43 | Diseño propio (3 unidades) |
| Soporte estructural servo cuello | 44 | Diseño propio (2 unidades) |
| Soporte general cabeza y su tapa trasera | 45, 47 | Diseño propio |
| Soporte columna cervical | 46 | Diseño propio |
| Cuello | 34–41 | Versión «new neck» de 3 servos con pistones, no el cuello clásico |
| Tornillería | — | Los largos que indica la página oficial no siempre calzan; se usó el que mejor cabía |

Los archivos de las piezas modificadas están en una carpeta del Drive del lab. Hay que subirlos a `hardware/stl/` con su licencia (las derivadas del InMoov siguen siendo CC BY-NC). Pendiente: documentar el armado del soporte con fotos.

## Servos (20)
Modelos según el doc del lab «02 - Diagrama eléctrico» (TABLA 1 de materiales ocupados y TABLA 2 por código, revisado el 18 dic 2026): los 15 de la cara (códigos 04–18) son **TowerPro MG90S**; la mandíbula (19) y el giro del cuello (20) son un **servo digital rojo de 20 kg·cm y 270°** (sin marca); los 3 del cuello (01–03) son **MG996R**. La lista de compra pedía JX PDI 1109MG y 6221MG «o equivalentes». Importa porque un servo de 270° no queda donde se le pide si se le trata como uno de 180°: los dos llevan `carrera_grados: 270` en `config/servos.yaml`. Falta confirmar con la etiqueta, al hacer la misión [M-02](../misiones/M-02-ficha-electrica.md), la marca del rojo. Electrónica: 1 PCA9685 y 1 Arduino UNO con MyRobotLab; el robot no lleva Nervo Board.

| Código | Servo | Hoy | Propuesta ([ADR-0006](../decisiones/0006-control-de-servos.md)) |
|---|---|---|---|
| 19 | Mandíbula | PCA 0x40, canal 0 | igual |
| 06 | Labio superior | PCA 0x40, canal 1 | igual |
| 05 / 04 | Mejilla derecha / izquierda | PCA 0x40, canales 2 / 3 | igual |
| 10 / 08 | Ojo derecho: arriba-abajo / lateral | PCA 0x40, canales 4 / 5 | igual |
| 09 / 07 | Ojo izquierdo: arriba-abajo / lateral | PCA 0x40, canales 6 / 7 | igual |
| 13 / 11 | Párpado superior derecho / izquierdo | PCA 0x40, canales 8 / 9 | igual |
| 14 / 12 | Párpado inferior derecho / izquierdo | PCA 0x40, canales 10 / 11 | igual |
| 16 / 15 | Ceja derecha / izquierda | PCA 0x40, canales 12 / 13 | igual |
| 18 / 17 | Frente derecha / izquierda | PCA 0x40, canales 14 / 15 | igual |
| 01 | Cuello izquierdo | Arduino Uno, pin 10 | PCA 0x41, canal 0 |
| 02 | Cuello derecho | Arduino Uno, pin 6 | PCA 0x41, canal 1 |
| 03 | Cuello adelante | Arduino Uno, pin 9 | PCA 0x41, canal 2 |
| 20 | Giro del cuello | Arduino Uno, pin 5 | PCA 0x41, canal 3 |

El documento del equipo dice que todos parten en 90°. En párpados, labio y mandíbula, 90° puede quedar contra un tope: cada servo necesita su propio neutro, medido al calibrar (reto E1-2).

## Carcasa de la Pi
Ya hay una carcasa impresa; falta comprar el ventilador. La Pi 3B baja su velocidad al pasar los 80 °C, y con cámara, audio y detección va a trabajar cargada. Ojo con el micrófono: un ventilador cerca mete ruido que confunde al detector de voz y a la transcripción. Conviene poner el micrófono lejos del ventilador, o encenderlo solo sobre cierta temperatura con el overlay `gpio-fan` de Raspberry Pi OS (**no verificado** en esta carcasa).

## Audio
Falta el micrófono definitivo: se propone un arreglo de micrófonos con cancelación de eco y dirección de la voz, con el parlante conectado al mismo arreglo ([ADR-0010](../decisiones/0010-audio-de-la-cabeza.md)). Mientras tanto se prueba con un micrófono y un parlante de la casa. El jack de la Pi 3B es solo de salida, así que el micrófono va por USB (una tarjeta de sonido USB cuesta desde unos $1.100). Los puertos USB disponibles y el plan B con ESP32 están en [ADR-0006](../decisiones/0006-control-de-servos.md).

## Alimentación
Por ahora, la fuente de un compañero. Mínimo recomendado: 6 V y 10 A, con cable grueso al borne V+ de cada PCA, un condensador de 1000 µF en cada uno y la tierra común con el Arduino y la Pi (**no verificado** contra el consumo real; medirlo con la pinza amperimétrica del lab).

Relacionado: [servos.yaml](../../config/servos.yaml) · Up: [documentación](../README.md)
