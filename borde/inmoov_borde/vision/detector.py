"""Detección de caras con YuNet (ADR-0004, RF-05) y paso a coordenadas del contrato MQTT.

Coordenadas de imagen normalizadas de -1 a 1: x crece a la derecha, y hacia arriba, (0, 0) al centro
(contrato MQTT). La distancia se estima con el ancho de la cara y el campo de visión de la cámara (modelo
estenopeico), así que es aproximada: sirve para elegir a la persona más cercana, no para medir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

ANCHO_CARA_M = 0.15  # ancho típico de una cara adulta en la caja de YuNet (aproximado, no verificado)


@dataclass(frozen=True)
class Cara:
    x: float  # -1 izquierda … 1 derecha de la imagen
    y: float  # -1 abajo … 1 arriba
    ancho: float  # fracción del ancho de la imagen
    dist_m: float
    conf: float


class Detector:
    """Envuelve cv2.FaceDetectorYN. Usa 1 hilo por defecto para no competir con el resto (RNF-04)."""

    def __init__(
        self,
        modelo: str | Path,
        ancho: int = 320,
        alto: int = 240,
        umbral: float = 0.8,
        hfov_grados: float = 60.0,
        hilos: int = 1,
    ) -> None:
        import cv2

        cv2.setNumThreads(hilos)
        self.cv2 = cv2
        self.ancho, self.alto = ancho, alto
        self.det = cv2.FaceDetectorYN.create(str(modelo), "", (ancho, alto), umbral, 0.3, 20)
        self.det.setInputSize((ancho, alto))
        # distancia focal en píxeles a partir del campo de visión horizontal
        self.f_px = (ancho / 2) / math.tan(math.radians(hfov_grados) / 2)

    def detectar(self, imagen_bgr) -> list[Cara]:
        h, w = imagen_bgr.shape[:2]
        if (w, h) != (self.ancho, self.alto):
            imagen_bgr = self.cv2.resize(imagen_bgr, (self.ancho, self.alto))
        _, filas = self.det.detect(imagen_bgr)
        caras: list[Cara] = []
        if filas is None:
            return caras
        for f in filas:
            x0, y0, cw, ch, conf = float(f[0]), float(f[1]), float(f[2]), float(f[3]), float(f[-1])
            cx, cy = x0 + cw / 2, y0 + ch / 2
            caras.append(
                Cara(
                    x=max(-1.0, min(1.0, (cx / self.ancho) * 2 - 1)),
                    y=max(-1.0, min(1.0, 1 - (cy / self.alto) * 2)),
                    ancho=cw / self.ancho,
                    dist_m=round(ANCHO_CARA_M * self.f_px / max(cw, 1.0), 2),
                    conf=round(conf, 2),
                )
            )
        return caras
