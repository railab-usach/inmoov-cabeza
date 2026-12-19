---
title: Simulador de la cabeza en el navegador
date: 2026-12-18
tags: [simulador, gemelo, voz, vision, docker]
nivel: publico
---
# Simulador de la cabeza en el navegador

Tu computador hace de cabeza: **la cámara son sus ojos, el micrófono sus oídos y el parlante su voz**. El servidor del lab corre el mismo programa que irá en la Pi (ver caras, decidir a quién mirar, parpadear, mover la boca) y la conversación con IA. La cara se ve moverse en el [gemelo 3D](../gemelo/README.md). Lo decide el [ADR-0013](../../docs/decisiones/0013-simulador-en-el-navegador.md).

```mermaid
flowchart LR
  subgraph N["Tu navegador"]
    C["Cámara"]
    MI["Micrófono"]
    PA["Parlante"]
    V["Visor 3D"]
  end
  subgraph S["hp-node-01 (servidor del lab)"]
    B["borde: caras → mirada → animación<br/>(el mismo código de la Pi)"]
    VZ["voz: escucha → entiende → piensa → habla<br/>(Pipecat)"]
    R["libro de respuestas<br/>(fichas escritas)"]
    L["Ollama (LLM), opcional"]
    G["gemelo 3D (ROS 2)"]
  end
  C -- "cuadros JPEG" --> B
  MI -- "audio 16 kHz" --> VZ
  VZ -- "voz del robot" --> PA
  VZ <--> R
  VZ <-.-> L
  PA -. "nivel de la voz → boca" .-> B
  B -- "pose de los 20 servos (MQTT)" --> G
  G --> V
```

## Cómo se usa (para todos)
1. Pide a quien administra el servidor que el simulador esté encendido ([«Encender y apagar»](#encender-y-apagar)).
2. Abre el túnel desde tu computador (necesitas acceso SSH a `hp-node-01` por Tailscale) y déjalo abierto:
   ```bash
   ssh -N -L 8092:127.0.0.1:8092 <tu-usuario>@hp-node-01
   ```
3. Abre **http://localhost:8092** en Chrome o Firefox. Arriba debe decir «Borde: conectado».
4. **Encender cámara**: ponte frente al computador a menos de 1,5 m. El recuadro verde es la persona que mira el robot y el gemelo de la derecha gira hacia ti.
5. **Hablar con el robot**: permite el micrófono y habla normal. Contesta con [fichas escritas](../../contenido/README.md) (hoy, de maqueta) o dice que no sabe. Bajo la charla se ve de qué ficha salió. Si marcas «Dejar que el modelo converse», lo que no está en las fichas lo piensa el modelo y tarda entre 5 y 10 s (medido el 18 dic). Mientras el robot habla, el micrófono queda en silencio (como en la cabeza real). Usa audífonos si puedes.
6. **Nueva conversación** borra lo conversado y parte de cero.
7. **Probar boca** mueve la mandíbula con un sonido de prueba, sin IA.

¿Por qué el túnel? El navegador solo deja usar la cámara y el micrófono en páginas `https://` o en `localhost`. Para entrar sin SSH hay dos caminos, los dos con decisión pendiente (ADR-0013): HTTPS del lab con `tailscale serve`, o marcar la dirección como segura en Chrome (`chrome://flags/#unsafely-treat-insecure-origin-as-secure`), solo en tu navegador.

## Probar sin micrófono
Conectado a la red del lab (Tailscale), sin túnel ni permisos de cámara. Si no te abre el nombre corto, usa el completo que muestra Tailscale; con el túnel abierto, las mismas páginas están en `http://localhost:8092/equipo/`.

| Página | Para qué |
|---|---|
| `http://hp-node-01:8095` | Escribirle al robot una o muchas frases y ver qué contesta, de qué ficha, y copiar el resultado a un issue |
| `http://hp-node-01:8095/pantalla.html` | El gemelo a pantalla completa y lo que dice el robot, para una [tele](../../docs/ferias.md) |

## Encender y apagar
`bash /srv/inmoov-cabeza/servidor/robot.sh` muestra todas las órdenes: `estado`, `encender`, `apagar`, `actualizar`… La guía es la misión [M-11](../../docs/misiones/M-11-encender-y-apagar.md).

## Cómo se levanta la primera vez (quien administra el servidor)
Todo va en contenedores; necesita el [gemelo](../gemelo/README.md) encendido y Ollama con el modelo `qwen3:1.7b`.
1. `cd /srv/inmoov-cabeza/servidor/simulador`
2. `cp .env.ejemplo .env` y completa `GEMELO_IP` (la IP de Tailscale del servidor: `tailscale ip -4`) y `LLM_BASE_URL` (`http://<esa IP>:11434/v1`). Cada variable está explicada dentro del archivo; si falta una obligatoria, `docker compose` se detiene y lo dice.
3. `docker compose up -d --build` (la primera vez tarda unos minutos: baja unos 800 MB de modelos de voz y de caras).
4. `docker compose ps`: los tres servicios deben decir `healthy` o `running`.
5. Para apagarlo: `docker compose down`. El gemelo y Ollama siguen como estaban.

## Cambiar lo que el robot sabe
1. Edita las fichas en [`contenido/`](../../contenido/README.md).
2. Publica: `docker compose exec voz python publicar_libro.py`. Revisa las fichas, corre el examen y graba los audios. Si inventa algo o dice que controla un proyecto, **no publica** y el robot sigue con el libro anterior.
3. La conversación siguiente ya usa el libro nuevo, sin reiniciar.

| Para | Comando |
|---|---|
| Volver al libro anterior | `docker compose exec voz python publicar_libro.py --volver` |
| Ver cómo contesta, sin hablar | `docker compose exec voz python libro.py "¿Qué es el péndulo?"` |
| Resumen de turnos y tiempos | `docker compose exec voz python registro.py` |
| Salud de cada pieza | `curl -s http://127.0.0.1:8093/salud` |

**Para una feria**, en `.env`: `MODO_FIJO=1` (nadie cambia el modo desde la página) y `MAQUETAS=0` (solo fichas revisadas).

## Palabras
- **Borde:** el programa que va en la Pi de la cabeza. Aquí corre en el servidor y recibe la cámara del navegador.
- **VAD:** detector de voz; sabe cuándo alguien empieza y deja de hablar.
- **STT y TTS:** voz a texto y texto a voz.
- **Ficha:** una pregunta típica con su respuesta escrita.
- **LLM:** el modelo de lenguaje, que aquí es opcional (`qwen3:1.7b` en Ollama, sin GPU).
- **Half-duplex:** o se escucha o se habla, no las dos a la vez. Evita que el robot se escuche a sí mismo.
- **Contexto seguro:** página `https://` o `localhost`; el navegador solo ahí presta la cámara y el micrófono.

## Lo técnico
| Servicio | Qué es | Escucha en |
|---|---|---|
| `web` | Caddy 2.11.9: la página y una sola puerta para todo (mismo origen) | `127.0.0.1:8092` (`SIM_BIND`, `SIM_PUERTO`); la página del equipo y la pantalla, en la red del lab, `:8095` (`EQUIPO_BIND`, `EQUIPO_PUERTO`) |
| `borde` | `borde/` con `python -m inmoov_borde.sim`: YuNet, seguimiento, atención, mirada y mezclador | `127.0.0.1:8094` (`/ws/vision`) |
| `voz` | Pipecat 1.19.0: Silero VAD + Smart Turn v3.2 → Parakeet v3 (sherpa-onnx) → libro de respuestas (`libro.py`) → LLM por `LLM_BASE_URL`, solo con `MODO=completo` → filtro de eco y emojis → audio grabado o Piper | `127.0.0.1:8093` (`/ws/voz`) |

- Rutas de la página: `/ws/vision` → borde, `/ws/voz` → voz, `/visor/` → visor del gemelo, `/puente` → `foxglove_bridge`. El protocolo de cada una está en la [especificación](../../docs/especificaciones/simulador.md).
- Los tres usan la red del servidor (`network_mode: host`) y escuchan solo en `127.0.0.1`: el firewall del servidor no deja que un contenedor llegue a Ollama ni a los puertos del gemelo, que escuchan en la IP de Tailscale.
- Un navegador a la vez: si entra otro, el anterior pierde la cámara (mensaje en pantalla) y la conversación.
- El borde publica la pose de los servos solo mientras hay un navegador conectado, para no pelear con el editor del gemelo.
- `inmoov/estado`: el borde publica `reposo` y `atencion` (por la cara, [ADR-0011](../../docs/decisiones/0011-la-mirada-se-cierra-en-la-pi.md)); la voz publica `escuchando`, `pensando` y `hablando`, y vuelve a `atencion` al terminar de hablar.
- Ni las caras ni el audio salen de la memoria. Por cada turno se guarda qué ficha salió y cuánto demoró, nunca lo que se dijo ([ADR-0008](../../docs/decisiones/0008-identidad-y-privacidad.md)).
- Licencias de los modelos de voz y de caras: en el [ADR-0013](../../docs/decisiones/0013-simulador-en-el-navegador.md#licencias).

Up: [documentación](../../docs/README.md)
