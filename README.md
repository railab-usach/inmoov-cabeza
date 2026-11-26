# Cabeza del InMoov · RAI Lab USACH

La cabeza y el cuello del [InMoov](https://inmoov.fr/headi2/) (i2Head, 20 servos) que mira a quien tiene al frente, conversa por voz, pone expresiones y recuerda a los integrantes, usando solo el hardware que tiene el laboratorio. Es un proyecto abierto del **RAI Lab** (Usach Robotics and AI Laboratory, DIMEC, USACH).

> [!NOTE]
> Estado (24 nov 2026): diseño. Las decisiones están como «propuesta» hasta validarlas en reunión, y todavía no hay código nuevo. El código hecho hasta el 21 nov queda fuera por ahora: primero se revisa la arquitectura y se eligen las herramientas comparando alternativas.

## Empieza aquí
- [Hoja de ruta](docs/hoja-de-ruta.md): los hitos y en qué orden van. El activo es **H1 · Cableado definitivo**.
- [Requisitos](docs/requisitos.md): qué tiene que cumplir el robot, con la prueba de cada cosa.
- [Tablero de tareas](https://github.com/orgs/railab-usach/projects/1): qué hay por hacer y quién está en qué.
- [Etapas y retos](docs/etapas.md): la lista completa de retos y lo que se aprende con cada uno.
- [Ruta de aprendizaje](docs/guias/ruta-de-aprendizaje.md): si recién llegas.
- [Decisiones](docs/decisiones/README.md), [revisión de arquitectura](docs/revision-arquitectura.md) y [especificaciones](docs/especificaciones/README.md): el diseño.
- Infraestructura (servidor, red, LLM): [railab-servidor](https://github.com/railab-usach/railab-servidor).

## Cómo está armado
| Pieza | Equipo | Hace |
|---|---|---|
| Firmware | Arduino Uno + 2 PCA9685 | Mueve los 20 servos a 50 Hz, suave y con límites |
| Borde | Raspberry Pi 3B | Cámara, detección de caras, arreglo de micrófonos, parlante, animación |
| Servidor | `hp-node-01` (Xeon) | Turno de voz (Pipecat), voz a texto y voz (sherpa-onnx), orquestador, identidad y memoria |
| GPU (opcional) | norea-node (GTX 1060) | LLM más grande, si una etapa lo pide |

## Estructura (planeada)
```
firmware/       Arduino: interpolación, límites, watchdog
borde/          Pi: visión, audio, animación, cliente MQTT
servidor/       orquestador, STT, TTS, identidad, memoria, panel
config/         servos.yaml y .env.ejemplo
herramientas/   mediciones e inventarios
docs/           vault de Obsidian (este índice)
```

## Licencias
- Código: [MIT](LICENSE).
- Documentación: CC BY-SA 4.0.
- Piezas 3D derivadas del InMoov de Gaël Langevin: CC BY-NC (uso no comercial), como el original.
