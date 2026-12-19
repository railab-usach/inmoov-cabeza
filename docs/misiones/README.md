---
title: Misiones de lab
date: 2026-11-26
tags: [misiones, indice]
nivel: tecnico
---
# Misiones de lab

Una misión es una tarea práctica de una tarde: vas al lab con la guía, montas o conectas algo, verificas que quedó bien y subes la evidencia al issue de la misión. No necesitas saber programar. Es el nivel 1 de la [metodología del lab](https://github.com/railab-usach/railab-servidor/blob/main/docs/metodologia.md).

Para tomar una, asígnate su issue y muévelo a «En curso» en el [tablero del lab](https://github.com/orgs/railab-usach/projects/1).

**Empieza aquí:** [M-00, conéctate y conoce el simulador](M-00-conoce-el-simulador.md). 45 minutos, sin programar ([issue #17](https://github.com/railab-usach/inmoov-cabeza/issues/17)).

| Misión | Qué se hace | ★ | Estado |
|---|---|---|---|
| [M-01](M-01-cuello-al-pca.md) | Pasar los 4 servos del cuello al segundo PCA9685 | ★ | disponible ([issue #1](https://github.com/railab-usach/inmoov-cabeza/issues/1)) |
| [M-02](M-02-ficha-electrica.md) | Ficha eléctrica: modelo y rango de cada servo, fuente, tierra común y consumo | ★ | después de M-01 |

**Para que el robot converse.** No hay que tocar cables ni programar:

| Misión | Qué se hace | ★ | Estado |
|---|---|---|---|
| [M-06](M-06-preguntas-reales.md) | Juntar 80 preguntas que la gente le haría al robot | ★ | disponible, con el visto bueno del encargado ([issue #10](https://github.com/railab-usach/inmoov-cabeza/issues/10)) |
| [M-07](M-07-hazlo-caer.md) | Escribir 60 frases tramposas para hacerlo fallar | ★ | disponible ([issue #11](https://github.com/railab-usach/inmoov-cabeza/issues/11)) |
| [M-08](M-08-escribir-fichas.md) | Escribir y revisar lo que el robot cuenta de cada proyecto | ★ | disponible ([issue #12](https://github.com/railab-usach/inmoov-cabeza/issues/12)) |
| [M-09](M-09-consultar-etica.md) | Preguntar al comité de ética si se puede grabar | ★ | disponible ([issue #13](https://github.com/railab-usach/inmoov-cabeza/issues/13)) |
| [M-10](M-10-voces-con-ruido.md) | Grabar voces con ruido de feria | ★★ | bloqueada por M-09 ([issue #14](https://github.com/railab-usach/inmoov-cabeza/issues/14)) |

M-03 a M-05 están en la [hoja de ruta](../hoja-de-ruta.md), todavía sin guía.

**Para ir a una feria:**

| Misión | Qué se hace | ★ | Estado |
|---|---|---|---|
| [M-11](M-11-encender-y-apagar.md) | Encender y apagar el robot, y que vuelva solo tras reiniciar | ★★ | disponible, con cuenta en el servidor ([issue #15](https://github.com/railab-usach/inmoov-cabeza/issues/15)) |
| [M-12](M-12-pantalla-en-la-tele.md) | Mostrar el gemelo en una tele | ★ | disponible ([issue #16](https://github.com/railab-usach/inmoov-cabeza/issues/16)) |

**Dónde se entrega todo:** en el issue de la misión o en un pull request, nunca por mensaje. La única excepción son los audios de M-10, que van en el servidor porque este repo es público.

## Plantilla
Copia este bloque en `M-XX-nombre.md`:

```markdown
---
title: "M-XX: <nombre>"
date: <fecha>
tags: [mision]
nivel: tecnico
---
# M-XX: <nombre>
**Objetivo:** una frase. **Por qué importa:** una frase.
**Para qué:** hito H? de la hoja de ruta. Cumple RF-xx o RNF-xx (criterios de requisitos.md). Depende de M-xx. Desbloquea M-xx.
**Tiempo:** ~N h · **Dificultad:** ★ · **Personas:** 1–2

## Materiales
| Qué | Cuántos | Dónde está |

## Seguridad
## Diagrama
## Pasos
## Verificación
## Si algo falla
## Entrega
```

Up: [documentación](../README.md)
