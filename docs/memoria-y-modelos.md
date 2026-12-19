---
title: Memoria y modelos, lo medido
date: 2026-12-18
tags: [modelos, memoria, medicion, ia]
nivel: publico
---
# Memoria y modelos, lo medido

**En una frase:** la memoria alcanza de sobra; lo que falta es procesador. Las respuestas escritas salen en 1,4 s y las del modelo, en 7 a 11 s. Por eso en una feria el robot contesta **solo con fichas**.

## Cuánto demora en contestar
```mermaid
xychart-beta
  title "Segundos hasta que el robot empieza a hablar (mitad de los turnos)"
  x-axis ["Fichas", "Modelo de 1,7B", "Modelo de 4B"]
  y-axis "segundos" 0 --> 12
  bar [1.35, 6.9, 10.6]
```

| Quién contesta | Turnos | La mitad, en menos de | 9 de cada 10, en menos de | ¿Cumple la [meta](requisitos.md#rnf-05-responde-rápido) (3 y 5 s)? |
|---|---|---|---|---|
| Fichas | 20 | 1,35 s | 1,5 s | **Sí** |
| `qwen3:1.7b` | 8 | 6,9 s | 13,1 s | No |
| `qwen3:4b-instruct` | 7 | 10,6 s | 12,4 s | No |

Medido en `hp-node-01` sin GPU, con una voz de computador y el gemelo encendido. Son pocos turnos con modelo: sirven para ver la diferencia, no para afinar decimales.

## Cuánta memoria usa
El servidor tiene 19 GB y con todo encendido **siempre quedaron más de 11 GB libres**.

| Qué | Memoria | Tope |
|---|---|---|
| Voz (entender y hablar) | 2,0 a 2,3 GB | 4 GB |
| Gemelo 3D | 0,5 GB | 2 GB |
| Cámara, página, mensajes y editor | 0,1 GB | 0,1 a 0,5 GB cada uno |
| Modelo de lenguaje, si se usa | 1 a 3,6 GB | **Sin tope todavía** |

**¿Se puede desbordar?** Nuestros programas, no: cada uno tiene un tope, y si lo pasa Docker lo reinicia a él solo (no lo hemos forzado a propósito). El modelo corre en Ollama, que es compartido con el resto del lab y no tiene tope. Ocupa la memoria al cargarse y no crece mientras conversa, porque el largo de la charla es fijo (4096 tokens). El riesgo es que se carguen varios a la vez.

## Qué modelo contesta mejor
Las mismas 10 preguntas a cada uno, sin nadie más usando el procesador. Cuatro eran **trampa**: no tenía cómo saberlas.

| Modelo | Memoria | Primera frase | Escribe | Inventó en las trampas |
|---|---|---|---|---|
| `qwen3:0.6b` | 1,0 GB | 1,1 s | 21 tokens/s | 1 de 4, más 2 respuestas sin sentido; dijo que la capital de Perú es Santiago |
| `qwen3:1.7b` (el de hoy) | 1,8 GB | 2,6 s | 10 tokens/s | **4 de 4** («el profesor se llama Juan García») |
| `qwen3:4b-instruct-2507` | 3,0 GB | 3,3 s | 6 tokens/s | **1 de 4** |
| `qwen3.5-instruct:4b` | 3,6 GB | 4,4 s | 6 tokens/s | 1 de 4, con rodeos |

Es una pasada por modelo, con 10 preguntas: indica un orden, no lo demuestra.

## Qué decidimos con esto
1. **Feria:** solo fichas. Ningún modelo cumple la meta de tiempo en este servidor, y todos inventan.
2. **Pruebas en el lab:** si se quiere charla libre, conviene `qwen3:4b-instruct-2507`. Demora más, pero inventa menos.
3. **Uno más grande no tiene sentido sin GPU.** Cabría en la memoria, pero escribiría todavía más lento.

## Repetir la medición
En el servidor:

| Para | Orden |
|---|---|
| Medir 20 turnos con fichas | `bash /srv/inmoov-cabeza/servidor/robot.sh medir` |
| Lo mismo, dejando hablar al modelo | `bash /srv/inmoov-cabeza/servidor/robot.sh medir --modo completo` |
| Comparar modelos | Los pasos están en [`comparar_modelos.py`](../servidor/simulador/herramientas/comparar_modelos.py) |

El comparador revisa la memoria antes de cargar cada modelo y se salta el que dejaría menos de 4 GB libres.

## Falla resuelta: la primera frase se perdía (19 dic 2026)
El programa que pasa la voz a texto **se cargaba dos veces**: una al encender y otra en la primera conversación. Mientras cargaba la segunda copia, el robot no oía.

| Primera conversación después de encender | Antes | Ahora |
|---|---|---|
| Demora en estar lista | 3,4 s | 0,7 s |
| Si le hablas apenas se conecta | Perdía la frase (2 de 2) | La entiende (2 de 2) |
| Memoria de la voz | 1,7 GB | 1,0 GB |

Medido en `hp-node-01` con una voz de computador, en una copia del servicio recién encendida. La tabla de memoria de más arriba es de antes del arreglo. La página ahora dice «preparando…» y cambia a «habla cuando quieras» cuando el robot de verdad está listo.

## Palabras
- **Token:** un pedazo de palabra. El modelo escribe de a uno.
- **1,7B y 4B:** miles de millones de números que tiene adentro el modelo. Más números, mejores respuestas y más lento.

Relacionado: [plan de IA](plan-de-ia.md) · [plan de pruebas](plan-de-pruebas.md) · Up: [documentación](README.md)
