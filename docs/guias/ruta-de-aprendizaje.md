---
title: Ruta de aprendizaje
date: 2026-11-24
tags: [guias, onboarding]
---
# Ruta de aprendizaje

Para quien llega al proyecto sin saber por dónde empezar. Cada paso toma entre una tarde y una semana, y termina con algo que funciona. No hace falta saberlo todo antes de tomar un reto: los retos de ★ están hechos para aprender.

| Paso | Qué aprendes | Cómo sabes que lo lograste | Reto que puedes tomar |
|---|---|---|---|
| 1. Red y acceso | Qué es una VPN, Tailscale, llaves SSH | Entras a `hp-node-01` sin clave | E0-2 |
| 2. Git y GitHub | `clone`, `commit`, ramas, *pull requests* | Tu primer *pull request* aceptado | E0-1 |
| 3. Leer el diseño | Qué es un ADR y qué es una especificación | Puedes explicar en 2 minutos por qué la boca corre en la Pi | E0-8 |
| 4. Python con `uv` | Entornos, versiones fijas, `.env` | Corres una herramienta del repo con `uv run` | E0-4, E0-5 |
| 5. MQTT | Publicar y suscribir, JSON | Ves tu mensaje en `mosquitto_sub` | E0-7 |
| 6. Servos | PWM, PCA9685, límites mecánicos | Mueves un ojo desde tu notebook con un mensaje MQTT | E1-2 |
| 7. Visión | OpenCV, detectores de caras | Ves las cajas de las caras en el panel | E2-1 |
| 8. Voz y LLM | VAD, STT, TTS, API estándar | Conversas con el robot desde tu notebook | E3-* |

## Recursos del lab
- Tutoriales de servos y del PCA9685, y armado del InMoov: carpeta «01 - Inmoov» del Drive del lab.
- Página oficial del i2Head: <https://inmoov.fr/headi2/>
- Estatuto del lab, con la filosofía de código abierto: «07 - Proyecto RAI Lab» en el Drive.

Relacionado: [etapas y retos](../etapas.md) · Up: [documentación](../README.md)
