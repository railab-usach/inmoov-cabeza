---
title: Misiones de lab
date: 2026-11-26
tags: [misiones, indice]
nivel: tecnico
---
# Misiones de lab

Una misión es una tarea práctica de una tarde: vas al lab con la guía, montas o conectas algo, verificas que quedó bien y subes la evidencia al issue de la misión. No necesitas saber programar. Es el nivel 1 de la [metodología del lab](https://github.com/railab-usach/railab-servidor/blob/main/docs/metodologia.md).

Para tomar una, asígnate su issue y muévelo a «En curso» en el [tablero del lab](https://github.com/orgs/railab-usach/projects/1).

| Misión | Qué se hace | ★ | Estado |
|---|---|---|---|
| [M-01](M-01-cuello-al-pca.md) | Pasar los 4 servos del cuello al segundo PCA9685 | ★ | disponible ([issue #1](https://github.com/railab-usach/inmoov-cabeza/issues/1)) |
| [M-02](M-02-ficha-electrica.md) | Ficha eléctrica: modelo y rango de cada servo, fuente, tierra común y consumo | ★ | después de M-01 |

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
