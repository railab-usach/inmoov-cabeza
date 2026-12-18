---
title: "Especificación: animación en reposo (mezclador E1-4)"
date: 2026-12-18
tags: [especificacion, animacion, borde, E1-4]
---
# Especificación: animación en reposo (mezclador por capas)

> [!NOTE]
> El porqué de cada cifra está en el [estado del arte](../estado-del-arte/animacion-en-reposo.md). El código está en [`borde/`](../../borde/README.md).

| Campo | Valor |
|---|---|
| Propósito | Que la cabeza parpadee, mueva los ojos y «respire» sola, mezclando capas con prioridad, y mande la pose a los servos o al gemelo |
| Corre en | Pi 3B (borde), o un laptop para probar con el gemelo. Python ≥ 3.12, `uv` |
| Etapa | E1-4 ([etapas](../etapas.md)); la capa de expresión queda lista para E1-5 |
| Decisiones que lo rigen | [ADR-0009](../decisiones/0009-estructura-del-codigo.md), [ADR-0011](../decisiones/0011-la-mirada-se-cierra-en-la-pi.md), [ADR-0012](../decisiones/0012-gemelo-digital-de-la-cara.md) |
| Estado | borrador: implementada y probada en el gemelo (salidas `gemelo`, `registro` y `nula`), revisada dos veces el 18 dic; sin revisar por el equipo; falta `serial` (H2) |

## Entradas y salidas
| Dirección | Canal | Nombre | Formato | Frecuencia |
|---|---|---|---|---|
| entra | archivo | `config/servos.yaml` | YAML (min, max, neutro, vel_max_gps) | al arrancar |
| entra | archivo | `.env` del borde | variables de abajo | al arrancar |
| sale | MQTT | `inmoov/servos/pose` | `{"v":1,"t":ms,"grados":{...}}` del [contrato](contrato-mqtt.md), QoS 0 | 25 Hz (`POSE_HZ`) |
| sale | log | consola | informe con parpadeos, CPU y RAM | al terminar |

Más adelante (E1-5) entra `inmoov/expresion` y llama a `Expresion.ir_a()`.

## Dependencias
| Librería | Versión fijada | Para qué | Licencia |
|---|---|---|---|
| paho-mqtt | 2.2.0 | Publicar la pose | EPL-2.0 o BSD-3-Clause |
| pydantic | 2.14.4 | Validar la configuración | MIT |
| pyyaml | 6.0.4 | Leer `servos.yaml` | MIT |
| pytest / ruff (desarrollo) | 9.2.0 / 0.17.6 | Pruebas y estilo | MIT |

Sin numpy: 20 canales a 50 Hz no lo necesitan, y así el proceso pesa menos en la Pi.

## Configuración
| Variable | Tipo | Por defecto | Unidad | Qué controla |
|---|---|---|---|---|
| `SALIDA_SERVOS` | texto | `gemelo` | — | `gemelo`, `registro`, `nula` o `serial` (H2) |
| `MQTT_HOST` | texto | `hp-node-01` | — | Broker del gemelo (nombre, nunca una IP en el repo) |
| `MQTT_PORT` | entero | `1884` | — | Puerto del broker del gemelo |
| `ANIM_HZ` | entero | `50` | Hz | Ritmo del mezclador (igual al firmware, RNF-02) |
| `POSE_HZ` | entero | `25` | Hz | Ritmo de publicación al gemelo |
| `ANIM_SEMILLA` | entero | (vacío) | — | Fija el azar para repetir una corrida |
| `SERVOS_YAML` | ruta | `config/servos.yaml` | — | Fuente de verdad de los servos |

## Estado interno
- `Mezclador.grados: dict[str, float]`: lo último que se mandó a cada servo (para limitar la velocidad).
- `Parpadeo`: `_proximo` (s), `_actual` (inicio del parpadeo en curso o `None`), `inicios: list[float]`.
- `Microsacadas`: `x`, `y` (fracción), `centro` (mirada de exploración), `_proximo`.
- `Respiracion`: `fase` (ciclos), tres procesos OU (ritmo, giro, lado).
- Cada capa tiene su `random.Random(semilla)`.

**Unidad común: la fracción.** Cada capa habla en fracción del rango del servo: 0 = neutro, +1 = `max`, −1 = `min` (la misma convención que el puente del gemelo). Calibrar (E1-2) cambia `servos.yaml`, no las capas.

## Pseudocódigo
```text
al_iniciar:
    servos ← leer servos.yaml (sin calibrar: neutro 90, ±45)
    capas  ← [Expresión(0, fija), Respiración(10, suma), Microsacadas(20, suma), Parpadeo(90, fija)]
    salida ← según SALIDA_SERVOS

cada 20 ms (ANIM_HZ):
    pose ← 0 en todos los servos
    para capa en capas, de menor a mayor prioridad:
        para (servo, valor, peso) en capa.muestra(t):
            si capa es «fija»: pose[servo] ← (1 − peso)·pose[servo] + peso·valor
            si capa es «suma»: pose[servo] ← pose[servo] + peso·valor
    recortar pose a [−1, 1]
    para cada servo: grados ← a_grados(pose); limitar el cambio a vel_max_gps·dt
    cada 2 pasos (POSE_HZ): salida.enviar(grados)

Parpadeo.muestra(t):
    si no hay parpadeo y t ≥ próximo: empieza; próximo ← t + lognormal(mediana 3,9 s, σ 0,4) (5 %: doble)
    peso ← cierre(t − inicio): sube en 110 ms (acelerando), 60 ms cerrado, baja en 160 ms (frenando)
                               → 97 % abierto a los ~300 ms, como Kwon 2013 (299 ± 8 ms)
    devuelve los 4 párpados → (−1 = min, peso): en el gemelo los cuatro cierran hacia min

Microsacadas.muestra(t):
    si t ≥ próximo: salto a centro + uniforme(±10 % lateral, ±6 % vertical); 12 %: nueva mirada de exploración
    próximo ← t + gamma(k=2, media 1,1 s), mínimo 0,25 s
    devuelve los 4 servos de ojos (ambos ojos iguales)

Respiración.muestra(t):
    ritmo ← 14 rpm + OU; fase += dt·ritmo/60
    cuello_adelante ← ±6 % con inspiración del 40 % del ciclo
    cuello_giro ← deriva OU (σ 4 %, τ 6 s)
    cuello_izq ← +lado, cuello_der ← −lado (otra deriva OU): opuestos ladean la cabeza; iguales se anulan
```

## Errores y modo degradado
- **Sin red o sin broker:** la animación sigue igual; paho reintenta cada 1–10 s y las poses sin conexión se descartan (QoS 0), no se acumulan ([RNF-03](../requisitos.md#rnf-03-si-se-corta-la-red-no-se-congela)).
- **Configuración mala:** se detiene al arrancar y dice qué variable falla.
- **La Pi se atrasa:** si el lazo va más de 0,5 s tarde, no intenta recuperar los pasos perdidos; el informe muestra `atraso_max_ms`.
- **Nunca** pide un ángulo fuera de `min`–`max` ni más rápido que `vel_max_gps`.

## Pruebas de aceptación
1. `cd borde && uv sync && uv run pytest`: las 29 de `tests/test_animacion.py`. Entre ellas, RF-03.1 con 20 semillas (10–20 parpadeos en 60 s simulados, coeficiente de variación de los intervalos > 0,25), que el parpadeo manda sobre la expresión, límites y velocidad, microsacadas conjugadas, ritmo de respiración, los cuatro párpados hacia `min`, la apertura de Kwon 2013 y los pistones opuestos.
2. Con el gemelo encendido: en una terminal `uv run python herramientas/contar_parpadeos.py --host <broker> --segundos 63`, y en otra `MQTT_HOST=<broker> uv run python -m inmoov_borde --duracion 60 --informe informe.json`. Debe dar 10–20 parpadeos contados desde MQTT. Resultado del 18 dic en la [bitácora](../bitacora/2026-12-18-mezclador.md).
3. En la Pi: la misma corrida con `--salida nula` para medir CPU y RAM (RNF-04). **Pendiente.**
4. En video: grabar el visor 60 s mientras corre el mezclador y contar los parpadeos desde los píxeles de los ojos. Debe dar lo mismo que el informe. Resultado del 18 dic: 16 = 16 = 16 (mezclador, MQTT y video) en la [bitácora](../bitacora/2026-12-18-mezclador.md).

## Qué aprendes haciéndolo
Animación por capas (como en los videojuegos y en Disney), ruido aleatorio que se ve natural, y por qué un servo de 600 °/s y 0,9° por cuenta pone límites a lo que se puede imitar de una cara humana.

Relacionado: [estado del arte](../estado-del-arte/animacion-en-reposo.md) · [índice de especificaciones](README.md)
