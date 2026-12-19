---
title: "M-11: encender y apagar el robot"
date: 2026-12-18
tags: [mision, servidor, docker]
nivel: publico
---
# M-11: encender y apagar el robot

**Objetivo:** que cualquiera del equipo con cuenta en el servidor pueda encender, apagar y revisar el robot, y que vuelva solo después de reiniciar. **Por qué importa:** en una feria no puede depender de una sola persona.
**Para qué:** [RNF-15](../requisitos.md#rnf-15-conversa-sin-internet) e hito Feria. Se junta con [S-07](https://github.com/railab-usach/railab-servidor/issues/7), que prueba el corte de luz.
**Tiempo:** ~1 h · ★★ · 1 persona con `sudo` en `hp-node-01`

## Lo que hay que saber
Todo se maneja con un solo comando, dentro del servidor:
```bash
bash /srv/inmoov-cabeza/servidor/robot.sh estado
```

| En vez de `estado` | Qué hace |
|---|---|
| `encender` | Enciende todo y espera a que pueda conversar |
| `apagar` | Apaga todo, y queda apagado aunque se reinicie el servidor |
| `reiniciar` | Lo primero que se prueba cuando algo anda raro |
| `actualizar` | Baja lo último del repo y publica las fichas nuevas |
| `volver` | Vuelve a las fichas de antes |
| `medir` | Conversa 20 turnos y mide el tiempo |
| `registros voz` | Los últimos mensajes, para pegar en un issue |

```mermaid
flowchart LR
  A["Se prende<br/>el servidor"] --> B["Aparece la red<br/>del lab"] --> C["inmoov.service"] --> D["Se enciende el robot"]
  X["robot.sh apagar"] -. "queda apagado" .-> C
```

## Seguridad
Antes de reiniciar el servidor, avisa en el grupo del lab: lo usan otros proyectos.

## Pasos
1. Entra al servidor: `ssh <tu-usuario>@hp-node-01`.
2. Corre `estado`, `apagar`, `estado` y `encender`. Mira que cada uno diga lo que hizo.
3. Instala el encendido automático, una sola vez:
   ```bash
   sudo cp /srv/inmoov-cabeza/servidor/inmoov.service /etc/systemd/system/
   sudo systemctl daemon-reload && sudo systemctl enable inmoov
   ```
4. Reinicia con `sudo reboot`. Espera 5 minutos sin tocar nada y corre `estado`.
5. Ahora `apagar`, reinicia otra vez y comprueba que **sigue apagado**. Termina con `encender`.

## Verificación
- Después del paso 4, los 7 servicios están encendidos y `estado` dice `"estado":"ok"`.
- `http://hp-node-01:8095` abre desde tu notebook.

## Si algo falla
| Qué ves | Qué hacer |
|---|---|
| `permission denied` | Tu usuario no tiene `sudo`: pídelo en [S-02](https://github.com/railab-usach/railab-servidor/issues/2) |
| «La dirección de red del robot no apareció» | `systemctl status tailscaled` |
| Un servicio no enciende | `robot.sh registros <servicio>`, y pega las últimas 20 líneas en el issue |

## Entrega
En un comentario del issue: la salida de `estado` después de cada reinicio y cuántos minutos demoró en volver. **Sin direcciones IP.**

Up: [misiones](README.md)
