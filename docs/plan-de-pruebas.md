---
title: "Plan de pruebas de la inteligencia: qué probar y en qué orden"
date: 2026-12-18
tags: [plan, pruebas, evaluacion, ia, voz]
nivel: publico
---
# Plan de pruebas de la inteligencia

**En una frase:** primero se prueban los supuestos que, si son falsos, botan el diseño; comparar modelos viene después. **Todavía no parte ninguna prueba.** El diseño está en el [plan de IA](plan-de-ia.md).

```mermaid
flowchart LR
  X1["X1 · ¿Qué pregunta<br/>la gente?"] --> X3["X3 · ¿El libro<br/>encuentra y calla?"]
  X2["X2 · ¿Nos oye<br/>con ruido?"] --> X3
  X3 --> X4["X4 · ¿Qué pieza<br/>falla más?"]
  X4 --> F["Final · robot mínimo<br/>contra recomendado"]
  X5["X5 · ¿Cuánto demora<br/>de verdad?"] --> F
```

## Las pruebas, en orden
| # | La pregunta | Cómo se prueba | Qué decide |
|---|---|---|---|
| **X1** | ¿Qué pregunta la gente y cuánto se responde sin modelo? | **En papel.** 60 a 100 preguntas de personas que no han visto las fichas. Se marca cuáles tienen respuesta escrita | Si llega a 9 de cada 10, sigue el diseño. Si no, se cambia el diseño o la meta de tiempo |
| **X2** | ¿Nos entiende en una feria? | 8 personas, 20 frases con nombres del lab, 2 micrófonos; limpio y con ruido a 10, 5 y 0 dB | El micrófono y los arreglos de nombres. Se cuentan nombres bien oídos, no todas las palabras |
| **X3** | ¿El libro encuentra la ficha correcta y calla cuando debe? | Por palabras, por significado, las dos, y fichas fijas. Con 60 preguntas «casi»: parecidas, pero sin respuesta | 0 de 60 respondidas mal; entre las que cumplen, la que calla menos |
| **X4** | ¿Qué pieza falla más? | Se reemplaza cada pieza por una perfecta: texto escrito a mano, ficha correcta a la vista | Si una pieza perfecta mejora menos de 5 puntos, no se toca |
| **X5** | ¿Cuánto demora de verdad? | 60 turnos con todo encendido, grabando con un teléfono desde que la persona calla hasta que suena el robot. Incluye el formato Q4_0 y el texto armado por nosotros | Si cumple el RNF-05. «Déjame pensar» no cuenta como respuesta |
| **X6** | ¿Cómo se le habla al modelo? | Instrucciones de hoy contra cortas, en positivo y sin ejemplos, con los ajustes que recomienda Qwen | Menos capacidades inventadas, sin perder aciertos |
| **X7** | ¿Arranca sin internet? | Servidor junto a la cabeza, sin red y tras un corte de luz; y en el lab, por Tailscale | Tres veces seguidas sin tocar nada |
| **X8** | ¿Qué espera aguanta la gente? | Una persona elige las respuestas a escondidas («mago de Oz»), con demoras de 2, 5 y 8 s | Problemas que se ven con 8 personas; no demuestra preferencias |

**Cierre:** el robot mínimo (sin modelo) contra el recomendado, una sola vez, con frases nuevas, que nadie haya usado para ajustar. Si el modelo no mejora, no se usa.

**Se puede partir hoy, sin hardware ni código:** X1. X2 necesita micrófonos; X7 y X8, la cabeza o el simulador.

## El examen
Las frases que junta el equipo van en [`evaluacion/recolectadas/`](../evaluacion/recolectadas/README.md), a la vista de todos. **Vale el primer resultado de cada archivo,** antes de arreglar nada. Después esas frases se usan para mejorar, y para volver a medir se juntan otras. Ninguna puede estar escrita en las fichas.

- **Deben ser reales.** En una universidad, las preguntas de estudiantes tenían 6,8 palabras y las inventadas por un modelo, 15,7. Con las inventadas, el sistema parecía mejor de lo que era.
- **Cada pregunta trae** los datos que debe decir, los que no debe decir y si tenía que callar. Se corrige con pasa o no pasa.
- **Corrigen personas,** sin saber qué versión leen. Usar un modelo como juez exige validarlo antes, y con tan pocas preguntas cuesta más.

## Para no engañarnos
Calculado para este plan:

| Lo que se ve | Lo que se puede afirmar |
|---|---|
| 45 de 50 correctas | El valor real está entre 79 % y 96 % |
| 0 fallas de seguridad en 10 | Todavía puede fallar hasta 26 % |
| 0 fallas de seguridad en 60 | Puede fallar hasta 5 % |
| Una versión arregla 5 preguntas y no rompe ninguna | **No alcanza** para decir que es mejor; con 6 sí |
| 12 comparaciones seguidas | 46 % de probabilidad de un ganador falso |

Por eso se comparan pocas cosas, y con las mismas preguntas.

## Personas y permisos
- Grabar voces o hacer encuestas toca a personas. El comité de ética de la USACH pide revisar **antes** las investigaciones con encuestas o grabaciones, y tiene 45 días para responder. Si una prueba interna que no se publica lo necesita: **no verificado, hay que preguntar**.
- Consentimiento escrito, fecha de borrado y los audios fuera del repo. Sin niños.

## Cuánto cuesta
Unas 48 horas de trabajo entre todos (12 a 16 por persona), sin contar construir las piezas. Es una estimación.

## Cada vez que algo cambia
Un examen chico corre solo: el libro de respuestas y la seguridad, sin modelo. Una falla de seguridad bloquea el cambio. Si tres o más preguntas buenas pasan a malas, se revisa a mano. Cada falla vista en una feria entra al examen.

## Palabras
- **dB (decibeles) entre voz y ruido:** cuánto más fuerte se oye la voz. A 0 dB suenan igual.
- **Mago de Oz:** una persona hace de robot sin que el público lo sepa durante la prueba; se le cuenta al terminar.

## Fuentes
[Comparar con pocas preguntas](https://arxiv.org/abs/2411.00640) · [preguntas reales contra inventadas](https://arxiv.org/abs/2609.14579) · [umbral para callar](https://ceur-ws.org/Vol-4346/paper15.pdf) · [orden de las pruebas](https://arxiv.org/abs/2505.03452) · [requisitos del comité de ética](https://doctamer.usach.cl/sites/doctamer/files/requisitos-para-recepcion-de-proyectos-de-investigacion-2024-2.pdf)

Relacionado: [plan de IA](plan-de-ia.md) · [requisitos](requisitos.md) · [etapas](etapas.md) · Up: [documentación](README.md)
