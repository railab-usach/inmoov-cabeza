---
title: "M-08: escribir lo que el robot cuenta"
date: 2026-12-18
tags: [mision, voz, contenido]
nivel: publico
---
# M-08: escribir lo que el robot cuenta

**Objetivo:** reemplazar las fichas de maqueta por respuestas verdaderas de los proyectos del lab. **Por qué importa:** el robot solo dice lo que está escrito en una ficha; si ahí hay un error, lo repite frente a todos.
**Para qué:** paso 2 del [montaje](../montaje.md) e hito H5. Se puede partir ya; mejora con lo que salga de M-06.
**Tiempo:** ~2 h por proyecto · ★ · 2 personas: una escribe y la otra revisa

## Materiales
La [guía de las fichas](../../contenido/README.md) y alguien que conozca bien el proyecto.

## Seguridad
Nada de datos personales. Si una ficha nombra a alguien del equipo, esa persona tiene que estar de acuerdo.

## Pasos
1. Elige un proyecto y avisa en el issue cuál tomaste.
2. Lee sus fichas de maqueta en [`contenido/fichas/`](../../contenido/fichas/).
3. Corrige cada una: que sea verdad, que tenga fuente y que suene bien en voz alta.
4. Agrega las que falten. Sirven las preguntas típicas: qué es, cómo funciona, para qué sirve, quién lo hizo, qué puede fallar.
5. Pásaselas a la otra persona. Si está de acuerdo, pone `estado: revisada` y su usuario de GitHub en `revisada_por`.

## Verificación
La revisión automática queda en verde. Si queda en rojo, el mensaje dice qué archivo arreglar.

## Si algo falla
| Qué ves | Qué revisar |
|---|---|
| «el tope es 40» | La respuesta es muy larga: pasa una parte a `mas` |
| «falta la fuente» | Pon el enlace o documento de donde sale el dato |
| Una pregunta del examen pasó a responderse mal | Tu ficha se parece a otra: cambia las preguntas, no el examen |

## Entrega
Un pull request con las fichas, hacia la rama `ingeso-y-gemelo`. Desde el navegador: abre la ficha en GitHub, aprieta el lápiz, corrige y elige **Commit changes… → Create a new branch → Create pull request**. Pega el enlace en el issue.

Si no te resulta, escribe en un comentario del issue la pregunta, la respuesta y la fuente, y otra persona la sube.

**Para oírla en el robot,** cuando el pull request esté aceptado: `bash /srv/inmoov-cabeza/servidor/robot.sh actualizar` en el servidor, y después se prueba en `http://hp-node-01:8095`.

Up: [misiones](README.md)
