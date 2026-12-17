---
title: Gemelo digital de la cara
date: 2026-12-17
tags: [gemelo, ros2, docker, expresiones]
nivel: publico
---
# Gemelo digital de la cara

Una copia en 3D de la cabeza del InMoov que se mueve igual que la real. Sirve para **diseñar expresiones y probar la animación sin tener el robot**, desde el navegador de cualquier computador conectado a la red del lab. Lo decide el [ADR-0012](../../docs/decisiones/0012-gemelo-digital-de-la-cara.md).

```mermaid
flowchart LR
  T["Tu navegador"] -->|mueves un control| E["Editor :8091"]
  E -->|"MQTT inmoov/servos/pose"| M["Mosquitto"]
  M --> P["Puente → ROS 2<br/>/joint_states"]
  P --> R["robot_state_publisher<br/>(URDF desde servos.yaml)"]
  R --> F["foxglove_bridge :8765"]
  F --> V["Visor 3D Lichtblick :8090"]
  V --> T
```

## Cómo se usa (para todos)
1. Conéctate a la red del lab con Tailscale ([guía](https://github.com/railab-usach/railab-servidor/blob/main/docs/guias/)).
2. Abre `http://hp-node-01:8091` en el navegador (si el nombre corto no resuelve, usa el nombre completo que muestra Tailscale, `hp-node-01.<tu-tailnet>.ts.net`).
   Si el panel de ajustes del visor tapa la cara, ciérralo con la **X**.
3. Mueve los controles: la cara de la derecha se mueve.
   **Piel y mecanismo:** como en la cabeza real, la piel de silicona recubre las piezas impresas que mueven los servos. En el panel de ajustes del visor, bajo *Custom layers*, el ojo de **Piel (silicona)** la apaga y deja ver el **Mecanismo (piezas impresas)**; otro clic la vuelve a mostrar.
4. Escribe un nombre (por ejemplo `contento`) y tu nombre, y aprieta **Guardar**. Queda en `config/expresiones.yaml`.
5. **Probar** pasa suave a una expresión guardada.

Los servos con `*` todavía no están calibrados: usan un rango provisorio de 90 ± 45° hasta el reto E1-2.

## Cómo se levanta (quien administra el servidor)
Todo va en contenedores: no se instala ROS 2 ni Python en el servidor, solo Docker.
1. `cd /srv/inmoov-cabeza/servidor/gemelo` (en `hp-node-01` el repo está clonado ahí; para actualizar: `git pull` y repetir el paso 3)
2. `cp .env.ejemplo .env` y completa `BIND_IP` con la IP de Tailscale del servidor (`tailscale ip -4`). Es la única variable obligatoria; cada una está explicada dentro del archivo. Si falta, `docker compose` se detiene y lo dice.
3. `docker compose up -d --build`
4. Revisa con `docker compose ps` que los cuatro servicios estén `running`.

## Palabras
- **Gemelo digital:** un modelo en el computador que copia los movimientos del robot real.
- **URDF:** archivo que describe las piezas del robot y cómo se mueven. Aquí se arma solo desde `config/servos.yaml`.
- **ROS 2:** el sistema de mensajes estándar de la robótica. Aquí corre solo en el servidor, dentro de un contenedor.
- **Contenedor:** una caja con un programa y todo lo que necesita, que se borra sin dejar rastro en el servidor.

## Lo técnico
| Servicio | Imagen | Puerto |
|---|---|---|
| `mqtt` | `eclipse-mosquitto:2.0.22` | 1884 (`GEMELO_MQTT_PORT`, temporal hasta S-05) |
| `ros` | `ros:jazzy-ros-base` + `robot_state_publisher` + `foxglove_bridge` | 8765 (`PUENTE_PUERTO`) |
| `visor` | `ghcr.io/lichtblick-suite/lichtblick` + vista `visor/default-layout.json` | 8090 (`VISOR_PUERTO`) |
| `editor` | `python:3.12-slim` + `paho-mqtt` 2.1.0 + `PyYAML` 6.0.2 | 8091 (`EDITOR_PUERTO`) |

- El visor abre directo en la cara con `visor/default-layout.json`. Un navegador que ya guardó otra vista la conserva: se borra en *Layouts*.
- Dos capas, mismos marcos: `/robot_description` lleva el mecanismo (de ahí salen los `/tf` de `robot_state_publisher`) y `/piel_description` la piel (`publicar_capa.py`, sin `/tf` propio). Las dos usan los mismos eslabones, así que la piel se mueve con los mismos `/joint_states` sin duplicar marcos. Las separa `generar_urdf.py --capa mecanismo|piel|todo`. Una vista guardada antes de las capas no muestra la piel: bórrala en *Layouts*.
- `foxglove_bridge` 3.6.3 solo acepta el protocolo `foxglove.sdk.v1`; Lichtblick lo soporta.
- Las expresiones que se guardan quedan en `config/expresiones.yaml` del servidor, fuera de git. Para sumarlas al repo, copia el archivo y ábrelo en un PR.
- El editor nunca manda un ángulo fuera de los límites de `servos.yaml`.
- El tema `inmoov/servos/pose` está en el [contrato MQTT](../../docs/especificaciones/contrato-mqtt.md).
- La cara usa la **cabeza InMoov clásica** (mallas reales; cejas, párpados, mejillas, labio y frente como cajas). **Es provisional:** el lab armó la i2Head, que no tiene un ensamble publicado. Detalle y licencia en [`ros/modelos/inmoov_clasica/README.md`](ros/modelos/inmoov_clasica/README.md); con `GEMELO_MODELO=cajas` vuelve a solo cajas.
- El cuello real usa dos servos laterales que trabajan juntos; el reto E1-6 corrige esa cinemática y modela la i2Head.

Up: [documentación](../../docs/README.md)
