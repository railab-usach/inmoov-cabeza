---
title: "ADR-0012: gemelo digital de la cara para avanzar sin el robot"
date: 2026-12-17
estado: propuesta
tags: [adr, simulacion, ros2, expresiones]
---
# ADR-0012: gemelo digital de la cara para avanzar sin el robot

- **Estado:** propuesta
- **Propone:** Camilo (17 dic 2026)
- **Validado por:** —
- **Evidencia:** el tablero al 17 dic: M-01 y M-02 (hito H1) sin avance desde el 4 dic, porque necesitan la cabeza en el lab; H3 (parece viva) y H4 (mira) son la demo de feria y hoy dependen de H1 y H2. [ADR-0002](0002-so-de-la-pi.md) y [ADR-0003](0003-mensajeria.md) ya dejan ROS 2 fuera de la Pi y, si se usa, en el servidor con un puente desde MQTT. El servidor `hp-node-01` no tiene GPU útil ([ficha](https://github.com/railab-usach/railab-servidor/blob/main/docs/hardware/hp-node-01.md)). Paquetes de ROS 2 para Ubuntu 26.04 y versiones de Lichtblick: **no verificado**.

## Contexto
Las expresiones, el parpadeo y la mirada (retos E1-4, E1-5 y E2-2) se escriben en el programa del borde ([ADR-0011](0011-la-mirada-se-cierra-en-la-pi.md)), pero hoy solo se pueden probar con la cabeza armada, cableada y con el firmware listo. Eso deja a casi todo el equipo esperando a H1 y H2, y a la cabeza como único equipo de pruebas. Una cara se describe con los ángulos de sus 20 servos: no hay choques ni fuerzas que simular, solo cinemática.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| A. Esperar el hardware | Nada nuevo que mantener | H3 y H4 quedan bloqueados por H1 y H2; una sola persona puede probar a la vez |
| B. ROS 2 + Gazebo | Estándar para simular robots; sirve si algún día se simula el cuerpo completo | La cara no necesita física; sin GPU, Gazebo renderiza por software y lento; instalación pesada para quien recién llega |
| **C. ROS 2 + modelo URDF + visor en el navegador (Lichtblick o RViz2), alimentado desde MQTT** | Solo cinemática, liviano; el visor dibuja en el computador de quien mira, no en el servidor; se aprende ROS 2 sin meterlo en la Pi; sirve de pantalla en la feria | Hay que escribir el URDF y un puente MQTT → `/joint_states`; la cara del gemelo es una aproximación (cajas y ejes), no la piel real |
| D. Visor 3D web propio (three.js), sin ROS | Lo más liviano; no instala nada | No se aprende ROS 2; hay que mantener un visor propio |

## Decisión propuesta
**Opción C.** Un gemelo cinemático de la cabeza:
1. **Un modelo, una fuente de verdad.** `herramientas/generar_urdf.py` arma el URDF desde [`config/servos.yaml`](../../config/servos.yaml): cada servo es una articulación con su rango. Al principio la geometría son cajas y esferas; las mallas de InMoov se agregan después, revisando su licencia ([RNF-09](../requisitos.md#rnf-09-licencias-claras)).
2. **Mismo código, otra salida.** El borde escribe las poses en una interfaz de salida con dos implementaciones: `serial` (el Uno, [ADR-0006](0006-control-de-servos.md)) y `gemelo`, elegida con `SALIDA_SERVOS` en la configuración. La salida `gemelo` publica los 20 ángulos en el tema nuevo `inmoov/servos/pose` (25 Hz) del [contrato MQTT](../especificaciones/contrato-mqtt.md).
3. **ROS 2 solo en el servidor, en contenedores.** Todo el gemelo es un `docker compose` (Mosquitto, ROS 2 Jazzy, visor y editor): no se instala nada más en `hp-node-01` y se borra sin dejar rastro. El servidor no tiene escritorio, así que todo se ve en el navegador de quien lo usa. Hay un **editor web de expresiones** con un control por servo que guarda cada expresión con nombre en `config/expresiones.yaml` ([guía](../../servidor/gemelo/README.md)).
4. **ROS 2 solo en el servidor.** Un nodo puente lee `inmoov/servos/pose` y publica `/joint_states`; `robot_state_publisher` y `foxglove_bridge` dejan el modelo listo para verlo en el navegador, desde el lab o por Tailscale.
5. **Gazebo no**, mientras la simulación sea solo de la cara. Se reabre si se simula el cuerpo o la mano.

```mermaid
flowchart LR
  subgraph Laptop["Laptop o Pi · programa del borde"]
    A["Animación y expresiones<br/>(E1-4, E1-5)"] --> S{"SALIDA_SERVOS"}
  end
  S -->|serial| U["Arduino Uno → PCA9685 → servos"]
  S -->|gemelo| M["MQTT · inmoov/servos/pose"]
  subgraph Servidor["hp-node-01 · ROS 2"]
    M --> P["Puente MQTT → /joint_states"] --> R["robot_state_publisher<br/>(URDF desde servos.yaml)"] --> F["foxglove_bridge"]
  end
  F --> V["Navegador: Lichtblick<br/>(lab, casa o feria)"]
```

## Cómo se valida
1. Publicar cada uno de los 5 nombres de [RF-04](../requisitos.md#rf-04-poner-expresiones-por-nombre) en `inmoov/expresion` cambia la cara del gemelo en 0,2 a 0,8 s.
2. Con H2 listo, el mismo módulo de animación mueve la cabeza real cambiando solo `SALIDA_SERVOS` (sin tocar código).
3. Con el gemelo, el servidor no pasa de 1 núcleo ocupado en promedio, para no competir con el LLM.
4. Si el gemelo no ayuda a terminar E1-4 o E1-5 antes que el hardware, se archiva con un ADR que reemplace a este.

## Consecuencias
- Nace el reto **E1-6 · gemelo digital** (★★, en [etapas](../etapas.md)): URDF desde `servos.yaml`, puente y visor. No depende de H1 ni de H2.
- E1-4 y E1-5 se pueden empezar ya desde un laptop; la validación con 5 personas de RF-03 y RF-04 sigue siendo con la cabeza real (con el gemelo solo se hace un piloto).
- El contrato MQTT suma `inmoov/servos/pose`. Para que el gemelo copie a la cabeza real en la feria, el borde puede publicar la pose a 5 Hz también con la salida `serial`.
- ROS 2 Jazzy va en contenedor, así que no depende del Ubuntu 26.04 del servidor; hay que instalar Docker en `hp-node-01`.

Relacionado: [ADR-0003](0003-mensajeria.md) · [ADR-0011](0011-la-mirada-se-cierra-en-la-pi.md) · [hoja de ruta](../hoja-de-ruta.md) · [índice de decisiones](README.md)
