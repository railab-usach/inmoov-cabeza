---
title: "M-06: juntar preguntas reales"
date: 2026-12-18
tags: [mision, voz, contenido]
nivel: publico
---
# M-06: juntar preguntas reales

**Objetivo:** anotar 80 preguntas que personas de verdad le harían al robot. **Por qué importa:** hoy el robot se prueba con preguntas que inventamos nosotros, y con esas siempre parece mejor de lo que es.
**Para qué:** prueba X1 del [plan de pruebas](../plan-de-pruebas.md) e hito H5 de la [hoja de ruta](../hoja-de-ruta.md). Antes de partir, confirma con el encargado del lab si basta su visto bueno o hay que esperar la respuesta de [M-09](M-09-consultar-etica.md).
**Tiempo:** ~2 h · ★ · 1 o 2 personas que **no** vayan a escribir respuestas (M-08)

## Materiales
| Qué | Cuántos |
|---|---|
| [Hoja de preguntas](hoja-de-preguntas.pdf): la página 1 es la guía | 1 |
| La página 2 de la misma hoja | 5 copias |
| Lápiz, y el robot apagado o una foto de él | 1 |

## Seguridad
Solo mayores de 18. Sin nombres, teléfonos, fotos de personas ni grabaciones. Quien no quiera seguir, para.

## Pasos
1. Imprime la hoja y lee la guía.
2. Busca 20 personas. Ojalá no más de 5 del lab: ellas ya saben qué hace el robot.
3. Muéstrales el robot apagado y anota **2 preguntas**.
4. Muéstrales los proyectos un minuto, sin explicarlos, y anota **2 más**.
5. Anota tal cual lo dicen, aunque sea una broma o una orden. No ayudes ni des ejemplos.

## Verificación
Tienes cerca de 80 preguntas, y en las hojas no hay ningún nombre.

## Si algo falla
| Qué pasa | Qué hacer |
|---|---|
| La persona se queda en blanco | Espera. Si no sale nada, deja la línea vacía |
| No juntas 20 personas | Con 15 ya sirve: anótalo en el issue |

## Cómo se sube (desde el navegador)
1. Abre la carpeta [`evaluacion/recolectadas`](https://github.com/railab-usach/inmoov-cabeza/tree/ingeso-y-gemelo/evaluacion/recolectadas) en GitHub.
2. **Add file → Create new file**, con el nombre `preguntas-<lugar>.txt` (por ejemplo, `preguntas-patio-eime.txt`).
3. Pega las frases, **una por línea**, sin numerarlas.
4. **Commit changes… → Create a new branch** y después **Create pull request**. Comprueba que arriba diga *base: `ingeso-y-gemelo`*.
5. Pega el enlace del pull request en el issue.

GitHub las prueba solo y muestra qué contestaría el robot: en el pull request, **Checks → Examen del libro de respuestas → Summary**.

**¿No te resulta?** Pega las frases en un comentario del issue, una por línea, y otra persona las sube.

## Entrega
- El archivo con las preguntas, escritas tal cual. **No subas fotos de las hojas:** podría aparecer un nombre.
- En el issue, cuántas personas respondieron y cuántas eran del lab.
- Las hojas de papel se botan cuando el archivo esté aceptado.

Up: [misiones](README.md)
