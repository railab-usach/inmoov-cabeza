---
title: Qué llevamos a una feria
date: 2026-12-18
tags: [feria, despliegue, gemelo]
nivel: publico
---
# Qué llevamos a una feria

Hay dos preguntas: **¿viaja el servidor?** y **¿llevamos una tele con el gemelo?** Salen cuatro formas de ir.

| | Sin tele | Con tele |
|---|---|---|
| **El servidor se queda en el lab** | **A** · Solo la cabeza | **B** · Cabeza, tele y un notebook |
| **El servidor viaja** | **C** · Cabeza, servidor y router | **D** · Todo lo anterior, tele y un notebook |

> **Hoy no se puede ninguna con la cabeza real:** todavía le faltan el firmware de los servos y el audio en la Pi. Con el **simulador** sí se puede ensayar B y, con el servidor al lado, D.

## Cuál elegir
```mermaid
flowchart TD
  I{"¿El recinto tiene buen<br/>internet, ya probado?"} -- "sí" --> Q["El servidor se queda"]
  I -- "no, o no sabemos" --> V["El servidor viaja"]
  Q --> T{"¿Hay espacio, enchufe<br/>y quien cuide la tele?"}
  V --> T
  T -- "sí" --> CT["Con tele"]
  T -- "no" --> ST["Sin tele"]
```
**Si hay dudas con el internet, viaja el servidor.** Sin red, la cabeza sola mira y parpadea, pero no conversa.

## Cómo se conecta
```mermaid
flowchart LR
  subgraph F["Feria"]
    C["Cabeza<br/>(Pi + Arduino)"]
    N["Notebook"] -- HDMI --> TV["Tele"]
  end
  S["Servidor<br/>(en el lab o en la feria)"]
  C <-- "oye, habla y mira" --> S
  S -- "gemelo y lo que dice" --> N
```
- **Si el servidor se queda:** la línea entre la feria y el lab va por Tailscale, con el internet del recinto o de un celular.
- **Si viaja:** todo va por cable a un router propio, sin internet.
- **La tele va en un notebook, no en el servidor.** Dibujar el gemelo en 3D sin tarjeta gráfica le quitaría procesador a la voz. La pantalla solo mira: si se cae, el robot sigue.

## Qué se carga en el auto
| | A | B | C | D |
|---|---|---|---|---|
| Cabeza, Pi, fuente de los servos y parlante | ✔ | ✔ | ✔ | ✔ |
| Celular con datos, de respaldo | ✔ | ✔ | | |
| Servidor, y su teclado y monitor por si acaso | | | ✔ | ✔ |
| Router propio y 2 cables de red | | | ✔ | ✔ |
| Tele, cable HDMI y notebook con su cargador | | ✔ | | ✔ |
| Zapatilla eléctrica | ✔ | ✔ | ✔ | ✔ |

## La pantalla de la tele
1. En el notebook, conectado a la red del lab, abre `http://hp-node-01:8095/pantalla.html`.
2. Haz clic una vez: queda en pantalla completa.
3. Se ve la cara moviéndose y, abajo, lo que dice el robot. **Nunca muestra lo que dijo la persona.**

## Antes de salir
En `servidor/simulador/.env` del servidor:

| Variable | Valor | Para qué |
|---|---|---|
| `MAQUETAS` | `0` | Que no salga ninguna respuesta inventada por nosotros |
| `MODO` | `solo_libro` | Que el modelo de lenguaje no conteste |
| `MODO_FIJO` | `1` | Que nadie lo cambie desde la página |

Y después `bash /srv/inmoov-cabeza/servidor/robot.sh actualizar`. Si todas las fichas siguen siendo de maqueta, no habrá nada que publicar y `estado` dirá `caido`: es a propósito.

## Qué falta para cada forma
| Falta | A | B | C | D | Dónde se hace |
|---|---|---|---|---|---|
| Firmware que mueva los 20 servos | ✔ | ✔ | ✔ | ✔ | Hitos [H1 y H2](hoja-de-ruta.md) |
| Cámara, micrófono y parlante conectados desde la Pi (hoy los pone el navegador) | ✔ | ✔ | ✔ | ✔ | Hitos [H4 y H5](hoja-de-ruta.md) |
| Fichas verdaderas | ✔ | ✔ | ✔ | ✔ | [M-08](misiones/M-08-escribir-fichas.md) |
| Saber si entiende con ruido | ✔ | ✔ | ✔ | ✔ | [M-10](misiones/M-10-voces-con-ruido.md) |
| Que la cabeza busque al servidor en la red local y después por Tailscale | ✔ | ✔ | ✔ | ✔ | Por pautar |
| Probar con el internet de un celular | ✔ | ✔ | | | Prueba X7 |
| Encender sin internet y tras un corte de luz | | | ✔ | ✔ | [M-11](misiones/M-11-encender-y-apagar.md) y X7 |
| Usuario y clave para los mensajes del robot | | | ✔ | ✔ | [RNF-14](requisitos.md#rnf-14-la-cabeza-solo-se-controla-a-sí-misma) |
| Probar la tele con un notebook del lab | | ✔ | | ✔ | [M-12](misiones/M-12-pantalla-en-la-tele.md) |

## Palabras
- **Gemelo digital:** la copia en 3D de la cabeza, que se mueve igual que la real.
- **Tailscale:** una red privada que une los equipos del lab aunque estén en lugares distintos. Necesita internet.

Relacionado: [dos formas de ir a una feria](plan-de-ia.md#dos-formas-de-ir-a-una-feria) · [hoja de ruta](hoja-de-ruta.md) · Up: [documentación](README.md)
