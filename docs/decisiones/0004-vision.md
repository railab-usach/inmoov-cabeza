---
title: "ADR-0004: visión (detectar, seguir y reconocer caras)"
date: 2026-11-24
estado: propuesta
tags: [adr, vision, opencv]
---
# ADR-0004: visión (detectar, seguir y reconocer caras)

- **Estado:** propuesta
- **Propone:** Camilo (auditoría del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** demo de Emilio del 16 nov (detección por color: «objeto celeste detectado»); documentación de OpenCV 5.x, donde `FaceDetectorYN` y `FaceRecognizerSF` siguen existiendo; README de Balter (identificar por QR o símbolos).

## Contexto
Para mirar a alguien hay que **detectar** su cara y **seguirla** cuadro a cuadro: es un lazo rápido. Para saludar por el nombre hay que **reconocerla**, pero basta hacerlo una vez por persona: es un proceso lento. La detección por color fue una buena primera prueba, pero depende de la luz y no detecta personas.

En OpenCV 5 los detectores Haar se movieron al paquete `contrib`. YuNet (detector) y SFace (reconocimiento) siguen en el núcleo y corren en CPU.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| Color en HSV (lo hecho) | Didáctico, muy rápido | Frágil a la luz; no detecta personas |
| Haar cascades | Clásico, liviano | En OpenCV 5 salió del núcleo; muchos falsos positivos |
| YuNet (OpenCV) | Moderno, chico, corre en CPU, devuelve 5 puntos de la cara | Hay que medir cuántos cuadros por segundo da en la Pi 3B |
| MediaPipe | Además entrega los puntos de los labios (sirve para saber quién habla) | Pesado para la Pi 3B; ruedas para `aarch64` **no verificadas** |
| Reconocer con SFace (OpenCV, Apache-2.0) | Misma librería; CPU; licencia libre | Algo menos preciso que ArcFace (**no verificado**) |
| Reconocer con ArcFace (InsightFace) | Muy preciso | Los modelos preentrenados son solo para uso no comercial; conviene GPU |
| Reconocer con AuraFace v1 (Apache-2.0) | Entrenada como ArcFace (ResNet100), pero con licencia libre | Más pesada que SFace; su paquete trae el detector SCRFD de InsightFace, de uso no comercial, que no se usa |

## Decisión
- **Detectar con YuNet en la Pi** a 320×240, si da 8 cuadros por segundo o más. Si no los da, la detección pasa al servidor ([ADR-0005](0005-video.md)).
- **Reconocer en el servidor con SFace o AuraFace**, lo que gane en el reto E4-1, una vez por persona y con [consentimiento](0008-identidad-y-privacidad.md).
- El color queda como reto didáctico para aprender OpenCV.
- MediaPipe (labios) se evalúa en la etapa E3, en el servidor.

## Cómo se valida
`herramientas/bench_yunet.py` en la Pi: cuadros por segundo y uso de CPU a 320×240 y a 640×480, con la cámara real.

Relacionado: [ADR-0005](0005-video.md) · [ADR-0008](0008-identidad-y-privacidad.md) · [índice](README.md)
