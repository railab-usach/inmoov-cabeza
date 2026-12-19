---
title: Hoja de ruta de la cabeza
date: 2026-11-26
tags: [plan, hitos]
nivel: tecnico
---
# Hoja de ruta de la cabeza

En qué orden se avanza, qué depende de qué y cuándo está terminado cada paso. No hay fechas: un hito termina cuando se cumplen sus [requisitos](requisitos.md). Cada hito activo es un *milestone* de GitHub, así que en el [tablero](https://github.com/orgs/railab-usach/projects/1) se ve cuánto le falta.

```mermaid
flowchart LR
  H1["H1 · Cableado definitivo"] --> H2["H2 · Firmware de servos"]
  H2 --> H3["H3 · Parece viva"]
  H3 --> H4["H4 · Mira a quien tiene al frente"]
  H4 --> F["Feria<br/>conectada al servidor por Tailscale"]
  H3 --> H5["H5 · Conversa"]
  SH2["Servidor SH2<br/>MQTT y LLM"] --> H5
  H5 --> H6["H6 · Recuerda"]
  H5 --> F
```

**La idea en una frase:** primero que se mueva bien (H1, H2), después que parezca viva y mire (H3, H4), y recién ahí la voz y la memoria (H5, H6). El servidor está siempre encendido en el lab y la cabeza lo alcanza por Tailscale desde donde esté, también desde una feria; solo los lazos rápidos, como la mirada, se cierran en la Pi para no sumar la latencia de la red. Es el orden de [ADR-0001](decisiones/0001-objetivo-y-principios.md): lo que más humaniza no es la IA.

**Hito activo: H1.** Las tareas de H1 son de bajo arrepentimiento: sirven sea cual sea la decisión final de los ADR abiertos.

## H1 · Cableado definitivo
**Para qué:** que los 20 servos queden en el mismo bus I2C, con la energía bien llevada y con cada servo identificado, antes de escribir el firmware.
**Termina cuando:** se cumplen los puntos 1 a 4 de [RNF-01](requisitos.md#rnf-01-cableado-seguro) y la prueba de M-01 mueve cada servo del cuello desde el PCA nuevo.
**Decisiones:** ninguna pendiente. Las dos opciones abiertas de [ADR-0006](decisiones/0006-control-de-servos.md) usan los dos PCA9685.

| Tarea | Qué deja | Cumple | Depende de | ★ |
|---|---|---|---|---|
| [M-01](misiones/M-01-cuello-al-pca.md) | El cuello en el PCA `0x41`, probado servo por servo | RNF-01 (1 a 3) | — | ★ |
| [M-02](misiones/M-02-ficha-electrica.md) | Modelo y rango de cada servo, fuente, tierra común y fotos en [hardware](hardware/README.md) | RNF-01 (2 y 4) | M-01 | ★ |

## H2 · Firmware de servos
**Para qué:** el Uno mueve los 20 servos suave, con límites y con un *watchdog*. Es la base de todo lo que viene.
**Termina cuando:** se cumplen [RF-01](requisitos.md#rf-01-mover-cada-servo-suave-y-dentro-de-sus-límites), [RF-02](requisitos.md#rf-02-volver-a-una-pose-segura), el punto 1 de [RNF-02](requisitos.md#rnf-02-movimiento-sin-tirones) y el punto 5 de RNF-01; `servos.yaml` queda calibrado y el CI compila el firmware.
**Decisiones:** [ADR-0006](decisiones/0006-control-de-servos.md) aceptado.

| Tarea | Qué deja | Cumple | Depende de | ★ |
|---|---|---|---|---|
| Especificación del firmware y del protocolo serial | Lo que tiene que hacer el firmware, con mensajes de ejemplo | — | ADR-0006 | Camilo |
| M-03 (reto E0-9) | RAM libre del Uno con ServoEasing y 20 servos: ¿alcanza el Uno o se pasa a ESP32? | RF-01 | M-01 | ★★ · por pautar |
| M-04 (reto E1-1) | `firmware/` con el protocolo, los límites y el *watchdog* | RF-01, RF-02, RNF-02 | especificación, M-03 | ★★★ · por pautar |
| M-05 (reto E1-2) | Los 20 servos calibrados en `servos.yaml` | RF-01, RNF-01 | M-04 | ★★ · por pautar |

## H3 · Parece viva
**Para qué:** que la cabeza en reposo parpadee, mueva los ojos y respire, y ponga cinco expresiones. Es lo que más se nota y casi no gasta cómputo.
**Termina cuando:** se cumplen [RF-03](requisitos.md#rf-03-parecer-vivo-en-reposo), [RF-04](requisitos.md#rf-04-poner-expresiones-por-nombre) y [RNF-04](requisitos.md#rnf-04-la-pi-no-se-ahoga), con la validación de las 5 personas.
**Decisiones:** [ADR-0002](decisiones/0002-so-de-la-pi.md), [ADR-0009](decisiones/0009-estructura-del-codigo.md) y [ADR-0011](decisiones/0011-la-mirada-se-cierra-en-la-pi.md) aceptados; especificación del borde escrita (Camilo).
**Retos:** E0-2 (inventario de la Pi), E1-4 (mezclador de animación) y E1-5 (expresiones).
**Se puede empezar desde ya:** con el gemelo digital (reto E1-6, [ADR-0012](decisiones/0012-gemelo-digital-de-la-cara.md)), E1-4 y E1-5 se escriben y se prueban en un laptop sin esperar H1 ni H2; la validación con personas sigue siendo con la cabeza real.

## H4 · Mira a quien tiene al frente
**Para qué:** que ponga atención y siga con la mirada a quien se acerca, con la mirada cerrada en la Pi para que no la atrase la red.
**Termina cuando:** se cumplen [RF-05](requisitos.md#rf-05-detectar-caras-al-frente), [RF-06](requisitos.md#rf-06-mirar-a-quien-tiene-al-frente), el punto 2 de RNF-02 y [RNF-03](requisitos.md#rnf-03-si-se-corta-la-red-no-se-congela).
**Decisiones:** [ADR-0004](decisiones/0004-vision.md), [ADR-0005](decisiones/0005-video.md) y ADR-0011 aceptados.
**Retos:** E0-3 (formatos de la cámara), E2-1 (YuNet), E2-2 (seguir la cara), E2-3 (convergencia de los ojos) y E2-4 (reposo y atención, ahora en la Pi).

## H5 · Conversa
**Para qué:** que escuche, responda con voz, mueva la boca y ponga cara según lo que dice.
**Termina cuando:** se cumplen [RF-07](requisitos.md#rf-07-conversar-en-español), [RF-08](requisitos.md#rf-08-mover-la-boca-con-la-voz), [RF-10](requisitos.md#rf-10-poner-cara-según-lo-que-dice), [RNF-05](requisitos.md#rnf-05-responde-rápido) y la parte de audio de [RNF-06](requisitos.md#rnf-06-privacidad). [RF-09](requisitos.md#rf-09-dejarse-interrumpir) entra cuando se compre el arreglo de micrófonos.
**Depende también de:** el hito SH2 del [servidor](https://github.com/railab-usach/railab-servidor/blob/main/docs/hoja-de-ruta.md) (MQTT y modelo de lenguaje, en `hp-node-01` o en norea-node compartido por Tailscale).
**Decisiones:** [ADR-0007](decisiones/0007-voz-y-conversacion.md) y [ADR-0010](decisiones/0010-audio-de-la-cabeza.md) aceptados.
**Retos:** E0-1, E0-5 y E0-6 (mediciones, que se pueden hacer antes y desde la casa porque no necesitan el robot), E2-5 y E3-1 a E3-6.
**Se puede probar desde ya:** mientras norea-node (GTX 1060) no esté en el lab, se usa por Tailscale con `LLM_BASE_URL` apuntando a él. La latencia es mayor, pero alcanza para probar la conversación; mover norea al lab no cambia el código.

## H6 · Recuerda
**Para qué:** que reconozca a los integrantes que aceptaron y responda sobre los proyectos del lab.
**Termina cuando:** se cumplen [RF-11](requisitos.md#rf-11-reconocer-a-los-integrantes), [RF-12](requisitos.md#rf-12-responder-sobre-los-proyectos-del-lab) y RNF-06 completo.
**Decisiones:** [ADR-0008](decisiones/0008-identidad-y-privacidad.md) aceptado.
**Retos:** E4-1 a E4-3.

## Feria
**Cómo va:** la cabeza (Pi, Uno y servos) viaja al recinto y conversa con el servidor del lab por Tailscale, que está siempre encendido. Antes se mide la latencia desde fuera del lab ([RNF-05](requisitos.md#rnf-05-responde-rápido)). Si el Wi-Fi del recinto falla, la cabeza sigue viva ([RNF-03](requisitos.md#rnf-03-si-se-corta-la-red-no-se-congela)) y queda el video de respaldo del kit de demo.
*18 dic 2026: se pide que en la feria todo corra local ([RNF-15](requisitos.md#rnf-15-conversa-sin-internet)). El servidor 1 puede viajar con la cabeza o quedarse en el lab y usarse por Tailscale: se preparan [los dos modos](plan-de-ia.md#dos-formas-de-ir-a-una-feria).*
**Termina cuando:** se cumple [RNF-10](requisitos.md#rnf-10-lista-para-feria).

## De dónde salen las tareas
Los retos de [etapas](etapas.md) son la lista completa de lo que hay que hacer y lo que se aprende con cada uno. Cuando un hito se activa, quien coordina convierte sus retos en tareas pautadas del tablero, con código `M-xx`, sus requisitos y su criterio de «listo». Solo se pautan las tareas del hito activo y del siguiente, para que el tablero no se llene de cosas lejanas.

| Reto | Hito | | Reto | Hito |
|---|---|---|---|---|
| E0-1, E0-5, E0-6 | H5 | | E1-3 | H1 (M-02) |
| E0-2 | H3 | | E1-1, E1-2 | H2 (M-04, M-05) |
| E0-3 | H4 | | E1-4, E1-5, E1-6 | H3 |
| E0-4, E0-7 | servidor (S-10, S-05) | | E2-1 a E2-4 | H4 |
| E0-8 | cualquiera | | E2-5, E3-1 a E3-6 | H5 |
| E0-9 | H2 (M-03) | | E4-1 a E4-3 | H6 |

## Cómo se toma una tarea
1. En el tablero, elige una tarea de «Por hacer» cuyas dependencias ya estén en «Listo». Una tarea en curso por persona.
2. Asígnatela y muévela a «En curso».
3. Lee los requisitos que cumple: sus criterios son tu definición de «listo».
4. Sigue los pasos. Si algo no calza con lo que ves en el lab, comenta en el issue antes de improvisar.
5. Deja la evidencia en el issue (foto, video o medición) y muévela a «En revisión». Si cambiaste archivos del repo, abre un PR.
6. Quien coordina revisa y la pasa a «Listo».

Relacionado: [requisitos](requisitos.md) · [plan de trabajo](plan-de-trabajo.md) · [etapas](etapas.md) · Up: [documentación](README.md)
