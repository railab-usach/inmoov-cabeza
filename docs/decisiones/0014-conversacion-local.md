---
title: "ADR-0014: la conversación corre completa en el servidor 1"
date: 2026-12-18
estado: propuesta
tags: [adr, ia, servidor, feria]
---
# ADR-0014: la conversación corre completa en el servidor 1

- **Estado:** propuesta
- **Propone:** Camilo (18 dic 2026)
- **Validado por:** —
- **Evidencia:** turno de 7,9 s de mediana en `hp-node-01` ([bitácora](../bitacora/2026-12-18-simulador.md)), velocidad de cuatro modelos y revisión de literatura ([plan de IA](../plan-de-ia.md)).

## Contexto
El [ADR-0007](0007-voz-y-conversacion.md) decía que, si el Xeon no cumplía los 3 s, el modelo pasaba a la GPU de norea-node. No los cumplió. Pero esa GPU es de una persona, se usa para otras cosas y no va a estar siempre. Además, el robot va a ferias, y el servidor puede viajar con él o quedarse en el lab.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| El modelo en la GPU de norea-node | Responde rápido | Depende de un equipo ajeno y de internet |
| **Todo en el servidor 1, con respuestas escritas primero** | No depende de nadie; no inventa en lo importante | Hay que escribir y mantener las fichas; la charla libre es lenta |
| Comprar una GPU para el lab | Rápido y propio | Plata; no está pedido |
| Un servicio en la nube | El mejor modelo | Internet, costo y datos de visitantes fuera del lab |

## Decisión
La conversación completa corre en el servidor 1. El robot responde con el libro de respuestas y usa el modelo solo cuando no alcanza. La GPU y el segundo servidor aceleran si están, pero nada depende de ellos. Se preparan dos modos de feria: servidor junto a la cabeza, o en el lab por Tailscale.

**Reemplaza** la regla de pasar el modelo a norea-node en el [ADR-0007](0007-voz-y-conversacion.md) y la medición final con esa GPU del [ADR-0013](0013-simulador-en-el-navegador.md).

## Cómo se valida
Con las pruebas X1, X5 y X7 del [plan de pruebas](../plan-de-pruebas.md): 9 de cada 10 preguntas reales se responden sin modelo, se cumple el [RNF-05](../requisitos.md#rnf-05-responde-rápido) y arranca sin internet. Si X1 falla, esta decisión se abre de nuevo.

## Consecuencias
- Los servicios dejan de escuchar solo en la dirección de Tailscale, y el de mensajes necesita usuarios y permisos.
- La cabeza busca primero al servidor en la red local y después por Tailscale.
- Si el servidor viaja, los otros proyectos del lab se quedan sin él esos días.

Relacionado: [plan de IA](../plan-de-ia.md) · [ADR-0011](0011-la-mirada-se-cierra-en-la-pi.md) · [índice](README.md)
