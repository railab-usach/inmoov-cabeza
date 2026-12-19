---
title: Documentación de la cabeza del InMoov
date: 2026-11-24
tags: [indice]
---
# Documentación de la cabeza del InMoov

Este `docs/` es un vault de Obsidian y también se lee en GitHub: los enlaces son markdown relativos. Para abrirlo en Obsidian, usa «Abrir carpeta como vault» sobre la raíz del repo. Si quieres ver también el servidor en el mismo grafo, abre la carpeta que contiene los dos repos.

## Secciones
- [Hoja de ruta](hoja-de-ruta.md): los hitos, en qué orden y qué depende de qué. **Empieza aquí.**
- [Requisitos](requisitos.md): qué tiene que hacer el robot y cómo se comprueba cada cosa.
- [Plan de trabajo](plan-de-trabajo.md): cómo se toma un reto, quién hace qué y las incógnitas que hay que resolver antes de construir.
- [Lo que el robot sabe decir](../contenido/README.md): las fichas con sus respuestas, y cómo escribir una.
- [Misiones de lab](misiones/README.md): tareas prácticas de una tarde, paso a paso, para partir sin saber programar.
- [Etapas y retos](etapas.md): qué se hace y en qué orden; elige tu reto aquí.
- [Decisiones (ADR)](decisiones/README.md): qué se decidió, por qué y qué falta validar.
- [Revisión de arquitectura](revision-arquitectura.md): cada pieza comparada con las alternativas vigentes (24 nov 2026).
- [Estado del arte](estado-del-arte/README.md): qué se hace hoy en cada tema y qué cabe en nuestro hardware, antes de diseñar.
- [Plan de IA](plan-de-ia.md): cómo el robot responde sin inventar, con un libro de respuestas y un modelo chico, todo local.
- [Cómo se monta](montaje.md): las piezas, el orden para construirlas y cómo queda corriendo sin internet.
- [Memoria y modelos](memoria-y-modelos.md): cuánto demora y cuánta memoria usa cada modelo, medido en el servidor.
- [Qué llevamos a una feria](ferias.md): con o sin servidor, con o sin tele, y qué falta para cada forma.
- [Plan de pruebas de la inteligencia](plan-de-pruebas.md): qué probar, en qué orden y qué decide cada prueba.
- [Especificaciones](especificaciones/README.md): el diseño a nivel de pseudocódigo, versiones y variables.
- [Hardware](hardware/README.md): estado de la cabeza, piezas modificadas, servos y alimentación.
- [Ruta de aprendizaje](guias/ruta-de-aprendizaje.md): para quien llega.
- [Bitácora](bitacora/README.md): qué se hizo cada jornada.

## Cómo se trabaja
1. **Decidir:** un ADR con opciones y criterios; se valida en reunión.
2. **Especificar:** entradas, salidas, librerías, variables y pseudocódigo del módulo.
3. **Programar:** según la especificación, con pruebas.
4. **Medir y anotar:** en la bitácora, con el comando que produjo cada número.

Up: [README del repo](../README.md)
