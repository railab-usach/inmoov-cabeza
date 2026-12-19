---
title: Lo que el robot sabe decir
date: 2026-12-18
tags: [contenido, fichas, voz]
nivel: publico
---
# Lo que el robot sabe decir

Cada respuesta del robot es una **ficha**: un archivo corto con las formas en que la gente pregunta y lo que el robot contesta. Si ninguna ficha calza, dice que no lo sabe. Nunca inventa.

> **Hoy todas las fichas son de maqueta:** las inventamos para probar el sistema. Ninguna sale en una feria hasta que una persona la revise.

```mermaid
flowchart LR
  A["Escribes<br/>una ficha"] --> B["Otra persona<br/>la revisa"]
  B --> C["El examen<br/>corre solo"]
  C --> D["El robot<br/>la aprende"]
```

## Cómo es una ficha
[`fichas/pendulo/que-es.yaml`](fichas/pendulo/que-es.yaml):

```yaml
id: pendulo-que-es            # carpeta + nombre del archivo
estado: maqueta               # «revisada» cuando otra persona la aprobó
fuente: https://github.com/railab-usach/pendulo-pid   # de dónde sale el dato
preguntas:                    # tres o más, como las diría la gente
  - ¿Qué es el péndulo?
  - ¿De qué se trata el péndulo?
  - Cuéntame del péndulo
respuesta:                    # una oración por línea; cada una termina en punto
  - Es un brazo con una hélice en la punta.
  - Le pides un ángulo y la hélice lo sostiene justo ahí.
mas:                          # lo que agrega si le dicen «cuéntame más» (opcional)
  - Un sensor mide la inclinación y un Arduino corrige la fuerza del motor muchas veces por segundo.
```

## Reglas para que suene bien
1. **Corta:** la respuesta tiene 40 palabras como máximo.
2. **Con fuente:** si no sabes de dónde sale el dato, no va.
3. **Para el oído:** sin siglas raras ni símbolos. Léela en voz alta antes de subirla.
4. **Sin prometer:** el robot cuenta sobre los proyectos, pero no controla ninguno.
5. **La escribe una persona y la revisa otra.** Al aprobarla se pone `estado: revisada` y `revisada_por`.

Si algo está mal, la revisión automática dice qué archivo es y qué hay que arreglar.

## Los otros archivos
| Archivo | Qué tiene |
|---|---|
| [`proyectos.yaml`](proyectos.yaml) | Los proyectos que conoce y las formas de nombrarlos |
| [`frases.yaml`](frases.yaml) | Las frases fijas: «no lo sé», «¿me lo repites?», «eso no lo controlo» |
| [`../evaluacion/`](../evaluacion/) | Las preguntas del examen. No se copian en las fichas: sería darle las respuestas |

**¿Quieres escribir una?** Es la misión [M-08](../docs/misiones/M-08-escribir-fichas.md).

Up: [documentación](../docs/README.md)
