---
title: Estado del arte
date: 2026-12-18
tags: [indice, estado-del-arte]
---
# Estado del arte

Cada etapa parte con una revisión de **qué se hace hoy** (papers con DOI verificado, repos y productos) y **qué cabe en nuestro hardware**: Raspberry Pi 3B de 1 GB, Arduino Uno + PCA9685 y servos MG90S, y el servidor `hp-node-01` (Xeon de 4 núcleos sin AVX2 ni GPU). Así el diseño no promete lo que los servos no pueden hacer.

| Tema | Reto | Documento |
|---|---|---|
| Animación en reposo: parpadeo, sacadas, respiración y mezcla por capas | E1-4 | [animacion-en-reposo.md](animacion-en-reposo.md) |
| Simular la cabeza con el navegador: voz a texto, LLM, voz, mirada y boca en el servidor del lab | E2-2, E3-2 a E3-5 | [simulador-voz-y-vision.md](simulador-voz-y-vision.md) |
| Qué sabe el robot y qué recuerda: fichas, RAG, embeddings, compactación y trazas | E4-2, E4-3 | [conocimiento-y-memoria.md](conocimiento-y-memoria.md) |

Up: [documentación](../README.md)
