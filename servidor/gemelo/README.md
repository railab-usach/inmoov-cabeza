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
   **Lo que ves son las piezas impresas de la i2Head**, la cabeza del lab, en su lugar real: mandíbula (naranjo), labio (rojo), mejillas (rosado), cejas y frente (verde), párpados (azul), ojos (blanco), sobre la estructura gris. Cada servo mueve su pieza; la pieza gira menos que el servo porque la mueve una biela.
   **Piel y mecanismo:** en el panel de ajustes del visor, bajo *Custom layers*, el ojo de **Piel (silicona)** prende y apaga la piel. Con la i2Head la piel todavía no está modelada, así que solo se ve el **Mecanismo (piezas impresas)**.
4. Escribe un nombre (por ejemplo `contento`) y tu nombre, y aprieta **Guardar**. Queda en `config/expresiones.yaml`.
5. **Probar** pasa suave a una expresión guardada.

Los servos con `*` todavía no están calibrados: usan un rango provisorio de 90 ± 45° hasta el reto E1-2.

## Cómo se levanta (quien administra el servidor)
Todo va en contenedores: no se instala ROS 2 ni Python en el servidor, solo Docker.
1. `cd /srv/inmoov-cabeza/servidor/gemelo` (en `hp-node-01` el repo está clonado ahí; para actualizar: `git pull`, repetir el paso 3 y `docker compose up -d --force-recreate visor`, porque el visor copia la vista de la cara solo al crearse)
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
- La cara usa la **i2Head** (`GEMELO_MODELO=i2head`, por defecto): 50 piezas de las STL oficiales de inmoov.fr, ubicadas con el ensamble de Artur Fedjukevits, más 2 pupilas de su modelo. Origen, licencias, confianza de cada pieza y lo que falta (piel, tapa superior) en [`ros/modelos/i2head/README.md`](ros/modelos/i2head/README.md). El contenedor `ros` baja las mallas al construirse (unos 37 MB); no van a git.
- Con `GEMELO_MODELO=i2head`, `generar_urdf.py --factores /tmp/factores.json` deja el rango de cada servo y de su pieza, y `puente.py` convierte el ángulo del servo al de la pieza (neutro → reposo, `max` → tope superior, `min` → tope inferior). Los límites del URDF son los de la pieza.
- Alternativas: `GEMELO_MODELO=clasica` (cabeza InMoov clásica, [`ros/modelos/inmoov_clasica`](ros/modelos/inmoov_clasica/README.md)) o `cajas` (solo cajas, sin descargar nada).
- El cuello real usa dos servos laterales que trabajan juntos y su base la diseñó Vicente: mientras llega ese CAD, el cuello son tres cilindros grises; el reto E1-6 corrige esa cinemática.

Up: [documentación](../../docs/README.md)
