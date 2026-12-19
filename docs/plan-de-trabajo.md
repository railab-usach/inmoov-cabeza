---
title: Plan de trabajo
date: 2026-11-26
tags: [plan, proceso, riesgos]
---
# Plan de trabajo: cómo avanzamos sin perdernos

Este documento existe porque hasta ahora construimos antes de planear. Funcionó para la demo, pero dejó código sin git que nadie más entiende, decisiones que no quedaron escritas y errores que aparecieron recién al probar. La meta es que **los errores que aparezcan sean solo los de ejecución**, no los que se podían prever al planear.

## 1. El ciclo de cada tarea
El orden lo da la [hoja de ruta](hoja-de-ruta.md): hitos que dependen unos de otros. Lo que cada tarea tiene que cumplir está en los [requisitos](requisitos.md). Cada tarea del [tablero](https://github.com/orgs/railab-usach/projects/1) nombra su hito y sus requisitos, y sigue los mismos cinco pasos:

1. **Tomarla.** Te asignas el *issue* en el tablero y lo mueves a «En curso». Si quieres tomar un reto de [etapas](etapas.md) que todavía no es tarea, abre un issue con la plantilla «Reto». Así nadie duplica trabajo y queda a la vista quién está en qué.
2. **Planear antes de construir.** Lee los requisitos que cumple la tarea: sus criterios son tu definición de «listo». En el issue escribes qué harás, con qué herramienta y versión ([versiones](especificaciones/versiones.md)), qué ADR sigues y cómo se comprueba que está listo. Revisa la lista de incógnitas (sección 4) y anota las que tocan tu reto. Si el reto es un módulo nuevo, primero va su especificación ([plantilla](especificaciones/plantilla-modulo.md)).
3. **Construir en una rama.** Nada directo a `main`. Rama `reto/E0-4-medir-llm`, por ejemplo.
4. **Pull request.** El CI revisa solo lo mecánico: si `servos.yaml` es válido, si el firmware compila, si el Python tiene errores, si los enlaces de la documentación funcionan. Quien coordina revisa el resto. Se une a `main` cuando el CI está en verde y hay una revisión.
5. **Bitácora.** Lo que mediste o aprendiste va a [bitácora](bitacora/README.md), aunque haya salido mal. Una medición fallida también es dato.

Si una decisión cambia, se escribe un ADR nuevo. No se cambia en silencio en el código.

## 2. Quién hace qué
| Rol | Quién | Qué hace |
|---|---|---|
| Encargado del proyecto | Vicente | Prioriza, consigue materiales, representa al proyecto ante el lab |
| Arquitectura y revisión | Camilo | Mantiene ADR y especificaciones, revisa los PR, toma los retos estancados |
| Tareas | Emilio, Balter y quien se sume | Toman una tarea del tablero a la vez, sin plazo impuesto; las dudas van en el issue |

Nadie es dueño exclusivo de una parte: si solo una persona sabe cómo funciona algo, ese conocimiento va a la documentación.

## 3. Orden de avance
El orden está en la [hoja de ruta](hoja-de-ruta.md): H1 cableado → H2 firmware → H3 parece viva → H4 mira → H5 conversa → H6 recuerda, con el servidor (hitos SH1 y SH2) en paralelo. Cada hito dice qué ADR tienen que estar aceptados antes de empezarlo. Las tareas de bajo arrepentimiento (las que sirven sea cual sea la decisión, como M-01 o las del servidor en SH1) no esperan la validación. Las mediciones de E0 que no necesitan el robot (modelo de lenguaje, voz) se pueden hacer antes y desde la casa.

Lo hecho antes del 24 nov (`~/serverinmoov` y el código de voz) queda fuera por ahora: se rescatan las ideas buenas cuando su reto llegue, no se parte de ese código.

## 4. Incógnitas y riesgos conocidos
Lo que todavía no sabemos y podría romper algo. Cada fila dice cómo se resuelve. Si encuentras una nueva, agrégala aquí en un PR.

| # | Área | Incógnita o riesgo | Qué pasa si no se resuelve | Cómo se resuelve | Reto |
|---|---|---|---|---|---|
| 1 | Servidor | El Xeon E5-1607 no tiene AVX2: algunas ruedas de `onnxruntime`, `sherpa-onnx` o Ollama podrían no correr o ir muy lentas | El turno de voz no baja de 3 s | Medir antes de elegir | E0-4, E0-5 |
| 2 | Pi 3B | Solo 1 GB de RAM y un bus USB 2.0 compartido con el Ethernet: cámara, micrófono, Arduino y red pasan por el mismo cable interno | Cuadros perdidos, audio con cortes, serial que se cae | Medir CPU, RAM y cuadros por segundo con todo conectado a la vez | E0-3, E2-1 |
| 3 | Pi 3B | Faltan ruedas de 64 bits (`aarch64`) para `opencv` u `onnxruntime`, o el SO quedó de 32 bits | No se instala la visión | Confirmar `uname -m` = `aarch64` en el inventario | E0-2 |
| 4 | Potencia | 20 servos pueden pedir varios amperes juntos; si la fuente cae, el Uno se reinicia | Movimientos bruscos, piezas impresas rotas | Fuente aparte para el V+ de los PCA, tierra común, medir la corriente al mover todos | E1-3 |
| 5 | Arduino | ServoEasing con 20 servos podría no caber en los 2 KB de RAM del Uno | El firmware se cuelga sin aviso | Compilar y leer la RAM libre; si no cabe, ESP32 (ADR-0006) | E0-9 |
| 6 | Mecánica | Los topes reales de cada servo no se conocen | Un servo empuja contra el tope, se quema o rompe la pieza | Calibrar a velocidad baja y llenar `servos.yaml` (el CI revisa que los límites tengan sentido) | E1-2 |
| 7 | Serial | El protocolo Pi → Uno necesita detectar mensajes cortados | Una pose corrupta mueve un servo al extremo | Marco con largo y suma de verificación, más el watchdog que lleva a neutro | E1-1 |
| 8 | Audio | El robot se escucha a sí mismo por el parlante | Se responde solo, en bucle | Silenciar el micrófono mientras habla hasta tener cancelación de eco (ADR-0010) | E3-1 |
| 9 | I2C | Los dos PCA9685 deben tener direcciones distintas (0x40 y 0x41, soldando A0) | Los dos responden a la vez | Escáner I2C antes de cablear servos | E0-9 |
| 10 | Red | Tailscale vence las llaves de los equipos y un corte de luz deja servicios abajo | El robot no se encuentra con el servidor | Llaves sin vencimiento y servicios con `systemd` que arrancan solos | railab-servidor |
| 11 | Temperatura | La Pi sin ventilador se frena por calor; con ventilador, mete ruido al micrófono | Visión lenta o audio sucio | Medir `vcgencmd measure_temp` con carga; ventilador lejos del micrófono | E0-3 |
| 12 | Privacidad | Guardar caras o voces de visitas es dato biométrico | Problema ético y legal | Sin biométricos de visitas; consentimiento escrito para integrantes (ADR-0008) | E4 |
| 13 | Licencias | ServoEasing es GPL-3.0 y algunas voces tienen licencias restrictivas | No se puede publicar el proyecto como se quiere | `firmware/` en GPL-3.0; revisar la licencia de cada voz | E0-6 |
| 14 | Secretos | Claves compartidas que circularon por chat | Cualquiera con el historial entra al servidor o al GitHub | Cuentas personales, cambiar las claves que circularon, nada de secretos en el chat ni en el repo | railab-servidor ADR-0003 |
| 15 | Servos | Mandíbula y giro del cuello son de 270° (servo rojo de 20 kg·cm, doc del lab), no de 180° | El mismo ángulo pedido los deja en otra posición y la calibración sale mal | Anotar el modelo y el rango de cada servo antes de calibrar | M-02 |
| 16 | MyRobotLab | Al pasar el cuello al PCA nuevo, MyRobotLab deja de moverlo, y cargar otro sketch borra su firmware del Uno | Una demo con MyRobotLab falla sin aviso | Avisarle a Vicente antes de M-01; para volver, recargar MRLComm y configurar el PCA `0x41` | M-01 |
| 17 | Red | La mirada pasaba por el servidor: desde fuera del lab, cada vuelta por Tailscale suma unos 195 ms | En una feria, o con el servidor lejos, los ojos siguen a la persona con atraso | La Pi cierra la mirada; el servidor, siempre encendido, sigue manejando la conversación ([ADR-0011](decisiones/0011-la-mirada-se-cierra-en-la-pi.md)) | H4 |
| 18 | Servidor | La BIOS del Z420 podría venir configurada para quedarse apagada después de un corte de luz (**no verificado**) | Tras un corte, nadie enciende el servidor y el robot no lo encuentra | Configurar el encendido automático en la BIOS y probar un corte real | railab-servidor S-07 |

## 5. Comunicación
La discusión técnica de cada reto va en su issue de GitHub; el grupo de WhatsApp queda para avisos. Zulip (ADR-0007 de `railab-servidor`) está en pausa hasta que el lab tenga UPS. Las decisiones no se toman en el chat: se proponen en un ADR o en el issue.
