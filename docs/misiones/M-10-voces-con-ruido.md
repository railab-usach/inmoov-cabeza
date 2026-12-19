---
title: "M-10: grabar voces con ruido"
date: 2026-12-18
tags: [mision, voz, sonido]
nivel: publico
---
# M-10: grabar voces con ruido

**Objetivo:** grabar a 8 personas leyendo 20 frases, en silencio y con ruido de feria. **Por qué importa:** todo lo medido hasta hoy es con voces de computador; no sabemos si el robot entiende a una persona en un lugar ruidoso.
**Para qué:** prueba X2 del [plan de pruebas](../plan-de-pruebas.md) e hito H5.
**Tiempo:** ~4 h · ★★ · 2 personas

> **Bloqueada.** No se graba a nadie hasta tener la respuesta de M-09.

## Materiales
| Qué | Cuántos |
|---|---|
| Micrófonos distintos (el del robot y uno de notebook o celular) | 2 |
| Parlante para el ruido | 1 |
| Teléfono con una app que mida decibeles | 1 |
| Consentimientos firmados | 8 |

## Seguridad
Solo mayores de 18, con consentimiento firmado y fecha de borrado. Los audios **nunca** van al repo.

## Pasos
1. Prepara 20 frases con nombres del lab: InMoov, péndulo, RAI Lab, USACH.
2. Cada persona las lee a 1 metro del micrófono, en silencio.
3. Repite con el ruido de fondo más bajo que la voz, parecido a la voz e igual a la voz (10, 5 y 0 dB de diferencia).
4. Nombra los archivos `persona-01_frase-01_ruido-10.wav`. Nada de nombres reales.

## Verificación
Hay 4 versiones de cada frase por persona y micrófono, y se escuchan completas.

## Entrega
- **Los audios, en el servidor, nunca en el repo** (que es público): `scp *.wav <tu-usuario>@hp-node-01:/srv/inmoov-lab/voces/`. Quien administra el servidor crea antes la carpeta, con permiso solo para el equipo.
- En el issue, cuántas personas, qué micrófonos y la fecha en que se borran los audios.

Up: [misiones](README.md)
