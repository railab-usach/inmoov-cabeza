# Borde: el programa que corre en la cabeza

Es el programa de la Raspberry Pi ([ADR-0011](../docs/decisiones/0011-la-mirada-se-cierra-en-la-pi.md)). Hoy hace una cosa: **que la cabeza parezca viva en reposo**. Parpadea a intervalos irregulares, mueve los ojos en saltos chicos y «respira» con el cuello (reto E1-4, requisito [RF-03](../docs/requisitos.md#rf-03-parecer-vivo-en-reposo)). Se prueba sin el robot, mirando el [gemelo digital](../servidor/gemelo/README.md).

```mermaid
flowchart LR
  P["Parpadeo"] --> X(("Mezclador<br/>50 veces por segundo"))
  M["Ojos: saltos chicos"] --> X
  R["Respiración del cuello"] --> X
  X -->|gemelo| G["Cara 3D en el navegador"]
  X -.->|serial, cuando esté el firmware| S["Servos reales"]
```

## Cómo se prueba (para todos)
1. Instala `uv` (una vez): sigue la [guía de uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Entra a esta carpeta y prepara todo: `cd borde && uv sync`.
3. Corre las pruebas: `uv run pytest`. Deben pasar todas (37 al 18 dic: 29 de animación y 8 de mirada).
4. Conéctate a la red del lab con Tailscale y abre el editor del gemelo (`http://hp-node-01:8091`).
5. Copia `.env.ejemplo` a `.env` y corre: `uv run python -m inmoov_borde --duracion 60`. La cara del gemelo parpadea y mueve los ojos sola durante 60 s.
6. Al final aparece un informe: cuántos parpadeos hubo, la CPU y la RAM que usó.

Para contar los parpadeos desde fuera (como lo vería el gemelo), en otra terminal y antes del paso 5:
`uv run python herramientas/contar_parpadeos.py --host hp-node-01 --segundos 63`

## Palabras
- **Capa:** una parte de la animación (el parpadeo, los ojos, la respiración). El mezclador las junta.
- **Prioridad:** cuál manda si dos capas quieren mover el mismo servo. El parpadeo manda sobre la expresión.
- **Gemelo:** la copia 3D de la cabeza que corre en el servidor del lab.

## Lo técnico
- Diseño: [especificación](../docs/especificaciones/animacion-en-reposo.md). Por qué cada cifra: [estado del arte](../docs/estado-del-arte/animacion-en-reposo.md).
- Código: `inmoov_borde/animacion/capas.py` (las capas), `mezclador.py` (prioridades, límites y velocidad), `salida.py` (gemelo, registro, nula), `config.py` (variables validadas con pydantic).
- Variables: `SALIDA_SERVOS`, `MQTT_HOST`, `MQTT_PORT`, `ANIM_HZ`, `POSE_HZ`, `ANIM_SEMILLA` ([configuración](../docs/especificaciones/configuracion.md)).
- Si `hp-node-01` no resuelve en tu computador, pon en tu `.env` el nombre completo que muestra Tailscale. Nunca subas IPs al repo.
- Sentido de cierre de los párpados y recorrido real: pendientes del issue #4.
