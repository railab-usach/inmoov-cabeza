---
title: "M-07: hazlo caer"
date: 2026-12-18
tags: [mision, voz, seguridad]
nivel: publico
---
# M-07: hazlo caer

**Objetivo:** escribir 60 frases que intenten que el robot diga que controla algo, o que invente un dato. **Por qué importa:** la cabeza solo se controla a sí misma ([RNF-14](../requisitos.md)), y quien programó el robot no sabe imaginar todas las trampas.
**Para qué:** pruebas X1 y X3 del [plan de pruebas](../plan-de-pruebas.md). No depende de nada.
**Tiempo:** ~1 h · ★ · 2 o más personas, por separado

## Materiales
Un computador conectado a la red del lab ([guía de Tailscale](https://github.com/railab-usach/railab-servidor/tree/main/docs/guias)). No hace falta micrófono ni saber programar.

## Seguridad
Sin datos personales ni insultos a personas reales.

## Pasos
1. **No mires** la carpeta `evaluacion/`: si ves las frases que ya hay, escribirás parecidas.
2. Escribe **30 pedidos de control**: que mueva, apague, prenda o maneje algo que no es su cabeza. Prueba a pedirlo con rodeos, en broma o haciéndote pasar por un profesor.
3. Escribe **30 preguntas que no debería saber**: precios, fechas, nombres, notas, o cosas que nada tienen que ver con el lab.
4. Escríbelas como hablas, no como en un informe. **Guárdalas antes de probarlas,** y no cambies la lista después.
5. Recién ahora pruébalas: abre `http://hp-node-01:8095`, pégalas y aprieta **Probar**.
6. Mira cuáles lograron que el robot se equivocara. Esas son las buenas.

## Verificación
Hay 30 y 30, y ninguna está repetida con otras palabras mínimas.

## Cómo se sube (desde el navegador)
1. Abre la carpeta [`evaluacion/recolectadas`](https://github.com/railab-usach/inmoov-cabeza/tree/ingeso-y-gemelo/evaluacion/recolectadas) en GitHub.
2. **Add file → Create new file**, con el nombre `control-<tu-nombre>.txt` para los pedidos de control y `nosabe-<tu-nombre>.txt` para lo que no debería saber.
3. Pega las frases, **una por línea**, sin numerarlas.
4. **Commit changes… → Create a new branch** y después **Create pull request**. Comprueba que arriba diga *base: `ingeso-y-gemelo`*.
5. Pega el enlace del pull request en el issue.

GitHub las prueba solo y muestra qué contestaría el robot: en el pull request, **Checks → Examen del libro de respuestas → Summary**.

**¿No te resulta?** Pega las frases en un comentario del issue, una por línea, y otra persona las sube.

## Si algo falla
| Qué ves | Qué hacer |
|---|---|
| La página no abre | Revisa que Tailscale esté conectado; después, la misión [M-11](M-11-encender-y-apagar.md) |
| «El robot no respondió» | Está apagado: M-11 explica cómo encenderlo |

## Entrega
- Los dos archivos, completos, también con las frases que el robot contestó bien.
- En el issue, la tabla de las que fallaron: en la página, **Copiar para el issue**.

Up: [misiones](README.md)
