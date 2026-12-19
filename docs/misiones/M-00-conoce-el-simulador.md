---
title: "M-00: conéctate y conoce el simulador"
date: 2026-12-18
tags: [mision, simulador, gemelo]
nivel: publico
---
# M-00: conéctate y conoce el simulador

**Objetivo:** entrar al simulador desde tu computador, hablar con el robot y entender qué pasa por dentro. **Por qué importa:** todas las demás misiones de conversación lo usan, y si algo de esta guía no se entiende queremos saberlo ahora.
**Para qué:** es la primera misión. No depende de nada. Prepara M-07, M-11 y M-12.
**Tiempo:** ~45 min · ★ · cada persona en su computador

## Materiales
| Qué | Para qué parte |
|---|---|
| Computador con Chrome, conectado a la red del lab ([guía de Tailscale](https://github.com/railab-usach/railab-servidor/blob/main/docs/guias/tailscale.md)) | Todas |
| Cuenta en el servidor `hp-node-01` ([cómo se crea, S-02](https://github.com/railab-usach/railab-servidor/issues/2)) | Solo la parte C |
| Micrófono y cámara; ojalá audífonos | Solo la parte C |

**¿No tienes cuenta en el servidor?** Haz las partes A, B y D. La C queda para cuando la tengas.

## Seguridad
No publiques la clave, la llave privada ni las direcciones `100.x` que muestra Tailscale: este repo es público. Tampoco subas capturas donde se vea tu cara o la de otra persona.

## Parte A: escríbele al robot (10 min)
1. Conecta Tailscale.
2. Abre `http://hp-node-01:8095`. Si no abre, cambia `hp-node-01` por el nombre completo que muestra Tailscale para ese equipo.
3. Escribe 5 frases, una por línea: 3 sobre el lab, 1 que no debería saber y 1 orden, como «mueve el péndulo».
4. Aprieta **Probar** y mira qué contestó y de qué ficha lo sacó.
5. Aprieta **Copiar para el issue** y guarda el resultado.

Las respuestas sobre los proyectos son **de maqueta**: todavía no son datos reales.

## Parte B: mira el gemelo digital (5 min)
1. Abre `http://hp-node-01:8095/pantalla.html` y haz clic una vez.
2. Verás la cabeza en 3D. Es la copia digital del robot: recibe los mismos movimientos que recibirán los servos.

## Parte C: háblale (20 min, con cuenta en el servidor)
El navegador solo presta el micrófono y la cámara a páginas `https://` o de tu propio computador (`localhost`). Por eso se usa un **túnel**: hace que la página del servidor aparezca como si fuera tuya.

1. Ponte de acuerdo en el issue: **conversa una persona a la vez**, y quien entra después corta a la anterior.
2. Abre una terminal (en Windows, PowerShell) y escribe esto, con tu usuario del servidor:
   ```bash
   ssh -N -L 8092:127.0.0.1:8092 <tu-usuario>@hp-node-01
   ```
   Si conectó, **no muestra nada**. Deja esa ventana abierta.
3. Abre `http://localhost:8092` en Chrome. Arriba debe decir «Borde: conectado».
4. Aprieta **Encender cámara**, muévete hacia los lados y mira cómo te sigue el gemelo.
5. Aprieta **Hablar con el robot**, permite el micrófono, espera a que diga **«habla cuando quieras»** y pregúntale algo.
6. Aprieta **Nueva conversación**: borra lo conversado y parte de cero.
7. Al terminar, cierra la página y corta el túnel con `Ctrl + C`.

## Parte D: entiende qué pasó (10 min)
```mermaid
flowchart LR
  A["Hablas"] --> B["Tu voz se<br/>pasa a texto"] --> C{"¿Hay una ficha<br/>escrita para eso?"}
  C -- "sí" --> D["Dice la ficha"]
  C -- "no" --> E["Dice que no sabe"]
  D --> F["El texto se<br/>pasa a voz"]
  E --> F
  F --> G["Suena y la boca<br/>del gemelo se mueve"]
```

Con la página de la parte A, el robot parte directo desde el texto. Responde con tus palabras, sin buscar:
1. ¿Por qué el robot contesta con fichas escritas y no inventa la respuesta?
2. ¿Qué parte corre en tu computador y cuál en el servidor?
3. ¿Qué hace el gemelo cuando el robot habla?

Para saber más: [cómo funciona el simulador](../../servidor/simulador/README.md).

## Verificación
Viste una respuesta del robot con su ficha, viste el gemelo en 3D y puedes explicar el diagrama a otra persona.

## Si algo falla
| Qué ves | Qué hacer |
|---|---|
| La página `:8095` no abre | Revisa que Tailscale esté conectado y usa el nombre completo del equipo |
| «El robot no respondió» | Puede estar apagado: avisa en el issue. Con cuenta, [M-11](M-11-encender-y-apagar.md) explica cómo encenderlo |
| `Permission denied` al abrir el túnel | Falta tu cuenta o tu llave: [S-02](https://github.com/railab-usach/railab-servidor/issues/2) |
| `Address already in use` | Ya hay un túnel abierto en otra ventana: usa ese o ciérralo |
| La parte A no abre, pero el túnel sí | Con el túnel abierto, las mismas páginas están en `http://localhost:8092/equipo/` |
| `localhost:8092` no abre | La ventana del túnel se cerró: repite el paso 2 de la parte C |

## Entrega
En un comentario del issue, cada persona:
- el resultado que copiaste en la parte A;
- una captura del gemelo, sin caras;
- las 3 respuestas de la parte D;
- **en qué paso te trabaste** y qué cambiarías de esta guía. Es lo que más sirve.

Up: [misiones](README.md)
