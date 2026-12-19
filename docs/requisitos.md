---
title: Requisitos de la cabeza
date: 2026-11-26
tags: [requisitos, plan]
nivel: tecnico
---
# Requisitos de la cabeza del InMoov

Esta página dice **qué tiene que hacer el robot y qué tiene que cumplir**, en frases que se pueden comprobar. Cada tarea del [tablero](https://github.com/orgs/railab-usach/projects/1) nombra los requisitos que cumple: antes de empezar sabes para qué sirve y cómo se prueba que quedó lista. El orden está en la [hoja de ruta](hoja-de-ruta.md).

```mermaid
flowchart LR
  O["Objetivo (ADR-0001)<br/>una cabeza que parece viva,<br/>mira y conversa"] --> H["Hitos<br/>H1…H6"]
  H --> R["Requisitos<br/>RF y RNF"]
  R --> T["Tareas del tablero<br/>M-01, M-02…"]
  T --> E["Evidencia<br/>foto, video o medición en el issue"]
```

**Palabras que se usan aquí**
- **RF, requisito funcional:** algo que el robot **hace** (mover un servo, parpadear, responder).
- **RNF, requisito no funcional:** **cómo** lo tiene que hacer (qué tan rápido, qué tan seguro, con qué recursos).
- **Criterio de aceptación:** la prueba que dice si se cumple: un número, un comando o un video. «Se ve bien» no es criterio.
- **Hito:** un grupo de requisitos que, cumplidos juntos, dejan algo que se puede mostrar.
- **Actor:** quién usa o recibe lo que pide el requisito. *Visitante* (público de una feria, sin enrolar), *integrante* (del lab, enrolado con consentimiento), *expositor* (quien monta y muestra la demo) y *equipo* (quien programa y mantiene).
- **Prioridad (MoSCoW):** *Must* (sin esto no hay demo de feria), *Should* (importante, pero la demo sale sin él), *Could* (si alcanza el tiempo) y *Won't* (ahora no, queda escrito). El corte es la demo de feria.
- **Tipo (FURPS+):** **F**uncionalidad, **U**sabilidad, fiabilidad (**R**), rendimiento (**P**), soporte y mantenimiento (**S**) y **+** restricciones (legales, licencias, seguridad física).
- **Verificar y validar:** *verificar* es comprobar que se construyó bien (una medición, una prueba en el CI); *validar* es comprobar con personas que sirve (las pruebas con 5 personas ajenas al proyecto). Los criterios de validación se marcan con **(Val)**.

Los números marcados como meta salen de los ADR y están **no verificados**: si la medición muestra que una meta es imposible con nuestro hardware, se ajusta aquí en un PR, con el dato en la bitácora.

## Contexto: la cabeza vista desde afuera
Qué entra y qué sale de la cabeza, sin mirar adentro. El servidor del lab queda **afuera**: es un sistema aparte (con sus propios [requisitos](https://github.com/railab-usach/railab-servidor/blob/main/docs/requisitos.md)) que la cabeza usa por Tailscale.

```mermaid
flowchart LR
  V(["Visitante"]) -- "cara y voz" --> C
  C -- "mirada, expresiones y voz" --> V
  I(["Integrante enrolado"]) -- "cara, voz y consentimiento" --> C
  C -- "saludo por nombre" --> I
  X(["Expositor"]) -- "encender, apagar y parar ya" --> C
  C -- "estado y salud" --> X
  C["Cabeza InMoov<br/>(Pi, Uno, servos,<br/>cámara, micrófono, parlante)"]
  C <-- "eventos MQTT y audio<br/>por Tailscale" --> S[["Servidor del lab<br/>(LLM, voz, memoria)"]]
  B[["Baúl de los repos del lab"]] -- "documentación" --> S
  E[["Red del recinto<br/>o hotspot"]] --- C
  P[["Enchufe 220 V"]] -- "energía" --> C
```

### Caso de uso CU-01 · Un visitante conversa con la cabeza en la feria
- **Actores:** visitante (principal), expositor.
- **Empieza cuando:** la cabeza está encendida, en reposo vivo y conectada al servidor.
- **Termina cuando:** el visitante se va y la cabeza vuelve a reposo sin guardar nada de él.
- **Flujo principal:**
  1. El visitante se acerca a menos de 1,5 m; la cabeza le pone atención y lo sigue con la mirada (RF-05, RF-06).
  2. El visitante pregunta en voz alta; la cabeza pone «pensando» (RNF-05).
  3. La cabeza responde con voz, moviendo la boca y con la cara que corresponde (RF-07, RF-08, RF-10).
  4. El visitante se va; tras 10 s sin caras vuelve a reposo (RF-06, RNF-06).
- **Flujos alternativos:**
  - **1a. Hay varias caras:** mira a la más cercana y no salta entre caras (RF-13).
  - **2a. Mucho ruido:** si no entiende, lo dice y pide repetir (RF-07).
  - **2b. Se cortó la red:** sigue mirando y parpadeando, y dice que está sin conexión (RNF-03, RF-14).
  - **3a. El visitante mete la mano en la mandíbula o el cuello:** el expositor la para en menos de 1 s (RNF-12).

## Resumen
| ID | Requisito | Hito | Prioridad | Actor | Tipo |
|---|---|---|---|---|---|
| [RF-01](#rf-01-mover-cada-servo-suave-y-dentro-de-sus-límites) | Mover cada servo suave y dentro de sus límites | H2 | Must | equipo | F |
| [RF-02](#rf-02-volver-a-una-pose-segura) | Volver a una pose segura | H2 | Must | expositor | F |
| [RF-03](#rf-03-parecer-vivo-en-reposo) | Parecer vivo en reposo | H3 | Must | visitante | F |
| [RF-04](#rf-04-poner-expresiones-por-nombre) | Poner expresiones por nombre | H3 | Must | visitante | F |
| [RF-05](#rf-05-detectar-caras-al-frente) | Detectar caras al frente | H4 | Must | visitante | F |
| [RF-06](#rf-06-mirar-a-quien-tiene-al-frente) | Mirar a quien tiene al frente | H4 | Must | visitante | F |
| [RF-07](#rf-07-conversar-en-español) | Conversar en español | H5 | Must | visitante | F |
| [RF-08](#rf-08-mover-la-boca-con-la-voz) | Mover la boca con la voz | H5 | Should | visitante | F |
| [RF-09](#rf-09-dejarse-interrumpir) | Dejarse interrumpir | H5 | Won't (sin micrófonos) | visitante | F |
| [RF-10](#rf-10-poner-cara-según-lo-que-dice) | Poner cara según lo que dice | H5 | Should | visitante | F |
| [RF-11](#rf-11-reconocer-a-los-integrantes) | Reconocer a los integrantes | H6 | Could | integrante | F |
| [RF-12](#rf-12-responder-sobre-los-proyectos-del-lab) | Responder sobre los proyectos del lab | H6 | Could | visitante | F |
| [RNF-01](#rnf-01-cableado-seguro) | Cableado seguro | H1 | Must | equipo | + |
| [RNF-02](#rnf-02-movimiento-sin-tirones) | Movimiento sin tirones | H2 | Must | visitante | P |
| [RNF-03](#rnf-03-si-se-corta-la-red-no-se-congela) | Si se corta la red, no se congela | H4 | Must | visitante | R |
| [RNF-04](#rnf-04-la-pi-no-se-ahoga) | La Pi no se ahoga | H3 y H4 | Must | equipo | P |
| [RNF-05](#rnf-05-responde-rápido) | Responde rápido | H5 | Must | visitante | P |
| [RNF-06](#rnf-06-privacidad) | Privacidad | H5 y H6 | Must | visitante | + |
| [RNF-07](#rnf-07-cada-pieza-se-prueba-sola) | Cada pieza se prueba sola | siempre | Should | equipo | S |
| [RNF-08](#rnf-08-configurable-reproducible-y-sin-secretos) | Configurable, reproducible y sin secretos | siempre | Should | equipo | S |
| [RNF-09](#rnf-09-licencias-claras) | Licencias claras | siempre | Must | equipo | + |
| [RNF-10](#rnf-10-lista-para-feria) | Lista para feria | Feria | Must | expositor | R |
| [RF-13](#rf-13-elegir-a-quién-mirar) | Elegir a quién mirar | H4 | Must | visitante | F |
| [RF-14](#rf-14-avisar-que-está-sin-red) | Avisar que está sin red | H5 | Should | visitante | U |
| [RNF-11](#rnf-11-aguanta-una-jornada) | Aguanta una jornada | Feria | Must | expositor | R |
| [RNF-12](#rnf-12-seguro-para-el-público) | Seguro para el público | H2 | Must | visitante | + |
| [RNF-13](#rnf-13-se-opera-sin-teclado) | Se opera sin teclado | Feria | Should | expositor | U |
| [RNF-14](#rnf-14-la-cabeza-solo-se-controla-a-sí-misma) | La cabeza solo se controla a sí misma | siempre | Must | equipo | + |
| [RNF-15](#rnf-15-conversa-sin-internet) | Conversa sin internet | Feria | Must | expositor | R |

## Lo que hace (funcionales)

### RF-01 Mover cada servo suave y dentro de sus límites
- **Qué:** el firmware recibe una pose por USB serial y lleva cada servo a su objetivo, con su velocidad máxima y sin pasarse de sus topes.
- **Se cumple cuando:**
  1. Una orden de pose mueve el servo pedido, y solo ese.
  2. Si se pide un ángulo fuera de rango, el servo se queda en su `min` o su `max` de [`servos.yaml`](../config/servos.yaml), nunca más allá.
  3. Medido en video, ningún servo supera su `vel_max_gps`.
- **Viene de:** [ADR-0006](decisiones/0006-control-de-servos.md). **Hito:** H2.

### RF-02 Volver a una pose segura
- **Qué:** al encender, y si la Pi deja de mandar órdenes, la cabeza va lento a su pose neutra. Así, un programa caído no deja un párpado forzado contra su tope.
- **Se cumple cuando:**
  1. Al encender, todos los servos llegan a `neutro` sin saltos bruscos.
  2. Si se **detiene el programa** que manda las poses, en menos de 2 s todos están en neutro. Ojo: desenchufar el USB no sirve como prueba, porque el Uno se apaga.
- **Viene de:** [ADR-0006](decisiones/0006-control-de-servos.md) (watchdog de 1 s). **Hito:** H2.

### RF-03 Parecer vivo en reposo
- **Qué:** aunque nadie le hable, parpadea, mueve los ojos en saltos chicos (microsacadas) y «respira» con el cuello.
- **Se cumple cuando:**
  1. En un video de 60 s cuenta entre 10 y 20 parpadeos, a intervalos irregulares.
  2. **(Val)** Se muestra la cabeza a 5 personas ajenas al proyecto, primero quieta y después con los microgestos: al menos 4 dicen que la segunda parece más viva.
- **Viene de:** [ADR-0001](decisiones/0001-objetivo-y-principios.md) (principio 1 y su validación). **Hito:** H3.

### RF-04 Poner expresiones por nombre
- **Qué:** cinco expresiones que se piden por nombre: atento, pensando, contento, sorpresa y duda.
- **Se cumple cuando:**
  1. Cada nombre, publicado en `inmoov/expresion`, pone su cara, y el cambio dura entre 0,2 y 0,8 s.
  2. **(Val)** Sin decirles cuál es, cada una de 5 personas ajenas al proyecto reconoce al menos 3 de las 5 expresiones.
- **Viene de:** [etapas](etapas.md), reto E1-5. **Hito:** H3.

### RF-05 Detectar caras al frente
- **Qué:** la Pi detecta caras con su cámara, sin ayuda del servidor.
- **Se cumple cuando:**
  1. YuNet procesa 8 cuadros por segundo o más a 320×240, con la animación corriendo al mismo tiempo.
  2. Detecta una cara de frente, entre 0,5 y 2 m y con la luz de la sala, en al menos 9 de 10 intentos.
- **Viene de:** [ADR-0004](decisiones/0004-vision.md). **Hito:** H4.

### RF-06 Mirar a quien tiene al frente
- **Qué:** cuando alguien se acerca, la cabeza le pone atención y lo sigue: los ojos se mueven primero y el cuello después.
- **Se cumple cuando:**
  1. Pasa de reposo a atención cuando una cara está a menos de 1,5 m, y vuelve a reposo tras 10 s sin caras.
  2. Con una persona caminando lento (unos 0,5 m/s) a 1 m, su cara se mantiene en el tercio central de la imagen.
  3. Al detenerse la persona, el cuello se pasa de largo una vez como máximo: no oscila.
- **Viene de:** [etapas](etapas.md), retos E2-2 y E2-4. **Hito:** H4.

### RF-07 Conversar en español
- **Qué:** escucha una pregunta en español y responde con voz.
- **Se cumple cuando:** de 10 preguntas fijas sobre el lab, responde bien al menos 8 y no inventa datos del lab en ninguna. Si no sabe algo, lo dice.
- **Viene de:** [ADR-0007](decisiones/0007-voz-y-conversacion.md). **Hito:** H5.

### RF-08 Mover la boca con la voz
- **Qué:** la mandíbula se abre y se cierra siguiendo el volumen de lo que dice.
- **Se cumple cuando:** en un video a 30 cuadros por segundo o más, la boca y el audio no se desfasan en más de 0,1 s.
- **Viene de:** [etapas](etapas.md), reto E3-5. **Hito:** H5.

### RF-09 Dejarse interrumpir
- **Qué:** si alguien le habla mientras habla, se calla y escucha.
- **Se cumple cuando:** a 1 m, con voz normal, deja de hablar en menos de 0,5 s en 9 de 10 intentos.
- **Viene de:** [ADR-0010](decisiones/0010-audio-de-la-cabeza.md). **Hito:** H5. Necesita el arreglo de micrófonos con cancelación de eco. Mientras no se compre, el robot no escucha mientras habla (*half-duplex*) y este requisito queda en espera.

### RF-10 Poner cara según lo que dice
- **Qué:** el modelo de lenguaje elige una emoción para cada respuesta y la cabeza pone la expresión que corresponde.
- **Se cumple cuando:** en 10 respuestas, la expresión calza con el contenido en al menos 8, según dos personas que no la programaron.
- **Viene de:** [etapas](etapas.md), reto E3-6. **Hito:** H5.

### RF-11 Reconocer a los integrantes
- **Qué:** saluda por su nombre a los integrantes que dieron su consentimiento por escrito, y recuerda de qué se habló la vez anterior.
- **Se cumple cuando:** reconoce a 5 integrantes enrolados con menos de 1 error en 20 intentos, y nunca le pone nombre a alguien que no está enrolado.
- **Viene de:** [ADR-0008](decisiones/0008-identidad-y-privacidad.md). **Hito:** H6.

### RF-12 Responder sobre los proyectos del lab
- **Qué:** responde preguntas sobre los proyectos del lab leyendo su documentación (el «baúl» de cada repo), en lenguaje simple para un visitante y en detalle para alguien técnico.
- **Se cumple cuando:** de 10 preguntas sobre 3 proyectos, responde bien al menos 8, y cada respuesta sale de un archivo del baúl.
- **Viene de:** [cómo trabajamos](https://github.com/railab-usach/railab-servidor/blob/main/docs/metodologia.md), sección 7. **Hito:** H6.

### RF-13 Elegir a quién mirar
- **Qué:** en una feria hay varias caras a la vez. La cabeza elige una y no salta entre ellas.
- **Se cumple cuando:** con 3 personas a distintas distancias entre 0,5 y 2 m, mira a la más cercana y no cambia de cara antes de 2 s, salvo que esa persona se vaya.
- **Viene de:** caso de uso CU-01 (flujo 1a); revisión de requisitos del 17 dic 2026. **Hito:** H4.

### RF-14 Avisar que está sin red
- **Qué:** si alguien le habla y no hay servidor, la cabeza lo dice con una frase grabada en la Pi en vez de quedarse muda.
- **Se cumple cuando:** con la red cortada, ante 5 intentos de hablarle, responde la frase grabada en 5 de 5 y sigue mirando.
- **Viene de:** caso de uso CU-01 (flujo 2b). **Hito:** H5.

## Cómo lo hace (no funcionales)

### RNF-01 Cableado seguro
- **Qué:** una falla eléctrica no puede reiniciar la Pi, quemar un servo ni romper una pieza impresa.
- **Se cumple cuando:**
  1. Los servos toman energía solo de su fuente, por el borne V+ de cada PCA9685; nunca de la Pi ni del pin de 5 V del Uno.
  2. Las tierras de la fuente, los PCA, el Uno y la Pi están unidas.
  3. Cada PCA tiene su condensador de 1000 µF en V+, con la polaridad correcta.
  4. Se conoce el modelo y el rango de cada servo (180° o 270°).
  5. La corriente medida con la pinza, con todos los servos moviéndose, queda bajo el 80 % de lo que da la fuente.
- **Viene de:** [ADR-0006](decisiones/0006-control-de-servos.md) y los riesgos 4 y 6 del [plan de trabajo](plan-de-trabajo.md). **Hito:** H1 (los puntos 1 a 4) y H2 (el 5, porque se necesita el firmware para mover todo junto).

### RNF-02 Movimiento sin tirones
- **Qué:** los servos se actualizan a ritmo fijo, y los lazos que deben responder en menos de 100 ms (servos, boca, mirada) no pasan por la red.
- **Se cumple cuando:**
  1. El firmware actualiza los servos 50 veces por segundo, con una desviación menor a 2 ms medida con la Pi cargada.
  2. La cara detectada llega a los ojos sin pasar por el servidor, en menos de 100 ms desde que se captura el cuadro ([ADR-0011](decisiones/0011-la-mirada-se-cierra-en-la-pi.md)).
- **Viene de:** [ADR-0001](decisiones/0001-objetivo-y-principios.md) (principio 2) y [ADR-0006](decisiones/0006-control-de-servos.md). **Hito:** H2 (punto 1) y H4 (punto 2).

### RNF-03 Si se corta la red, no se congela
- **Qué:** el servidor está siempre encendido en el lab y la cabeza lo alcanza por Tailscale, también desde una feria. Si la red se corta un rato (por ejemplo, el Wi-Fi del recinto), la cabeza sigue parpadeando, mirando y poniendo atención, y se reconecta sola. Solo la conversación espera a que vuelva la red.
- **Se cumple cuando:** con la red de la Pi cortada 2 minutos, la cabeza sigue en reposo vivo y sigue a quien se le acerca; al volver la red, conversa de nuevo sin reiniciar nada.
- **Viene de:** [ADR-0011](decisiones/0011-la-mirada-se-cierra-en-la-pi.md) (propuesta). **Hito:** H4.

### RNF-04 La Pi no se ahoga
- **Qué:** la Pi 3B tiene 1 GB de RAM y se frena con el calor. Con todo corriendo, tiene que quedarle margen.
- **Se cumple cuando:** tras 30 minutos con cámara, detección, animación y audio corriendo: CPU bajo el 80 %, más de 200 MB de RAM libre, menos de 80 °C y `vcgencmd get_throttled` en `throttled=0x0`.
- **Viene de:** [ADR-0002](decisiones/0002-so-de-la-pi.md) y los riesgos 2 y 11 del [plan de trabajo](plan-de-trabajo.md). **Hito:** H3 y se vuelve a medir en H4.

### RNF-05 Responde rápido
- **Qué:** una pausa larga antes de responder rompe la conversación.
- **Se cumple cuando:** en 20 turnos, la mediana desde que la persona calla hasta que el robot empieza a hablar es menor a 3 s, el 90 % de los turnos queda bajo 5 s, y a los 0,3 s ya pone la expresión «pensando». Se mide dos veces: en el lab y con la Pi conectada desde fuera del lab por Tailscale, como en una feria.
- **Viene de:** [ADR-0007](decisiones/0007-voz-y-conversacion.md). **Hito:** H5.

### RNF-06 Privacidad
- **Qué:** la cara y la voz son datos biométricos. No se guardan de visitantes, y de los integrantes solo con consentimiento escrito.
- **Se cumple cuando:** después de un día de uso, no queda en ningún equipo audio, video, foto ni vector de cara de alguien que no esté enrolado; y cada integrante enrolado tiene su consentimiento firmado.
- **Viene de:** [ADR-0008](decisiones/0008-identidad-y-privacidad.md). **Hito:** H5 (audio) y H6 (caras).

### RNF-07 Cada pieza se prueba sola
- **Qué:** cada módulo se prueba con datos falsos, sin esperar a que existan los demás ni el hardware.
- **Se cumple cuando:** cada módulo tiene al menos una prueba que corre en el CI sin hardware ni red, y las piezas solo se hablan por el [contrato MQTT](especificaciones/contrato-mqtt.md), el protocolo serial y `servos.yaml`.
- **Viene de:** [ADR-0001](decisiones/0001-objetivo-y-principios.md) (principio 4) y [ADR-0009](decisiones/0009-estructura-del-codigo.md). **Hito:** todos.

### RNF-08 Configurable, reproducible y sin secretos
- **Qué:** qué equipo, qué modelo y qué voz se usan se cambian en un `.env`, no en el código. Las versiones quedan fijadas. No hay IPs ni claves en el repo.
- **Se cumple cuando:** el CI está en verde (`servos.yaml` válido, firmware compila, `ruff`, enlaces y `gitleaks`), cada parte se instala con `uv sync` y ningún archivo del repo tiene una IP o una clave.
- **Viene de:** [ADR-0003](decisiones/0003-mensajeria.md) y [ADR-0009](decisiones/0009-estructura-del-codigo.md). **Hito:** todos.

### RNF-09 Licencias claras
- **Qué:** el proyecto se publica completo y abierto.
- **Se cumple cuando:** `firmware/` está bajo GPL-3.0 (por ServoEasing), el resto del código bajo MIT, la documentación bajo CC BY-SA 4.0, las piezas derivadas del InMoov bajo CC BY-NC, y cada voz y cada modelo tienen su licencia anotada en [versiones](especificaciones/versiones.md).
- **Hito:** todos.

### RNF-10 Lista para feria
- **Qué:** la demo no puede depender de la suerte ni de una sola persona.
- **Se cumple cuando:** la demo, conectada al servidor del lab por Tailscale desde el recinto, funciona 3 veces seguidas sin tocar nada; al menos 2 personas del equipo la saben explicar y el kit de `docs/demo/` está completo ([cómo trabajamos](https://github.com/railab-usach/railab-servidor/blob/main/docs/metodologia.md), sección 6).
- **Hito:** Feria.

### RNF-11 Aguanta una jornada
- **Qué:** una feria dura horas, no 30 minutos.
- **Se cumple cuando:** encendida 4 h seguidas con visitas cada pocos minutos, no se reinicia, ningún servo se calienta al tacto (menos de 60 °C) y la Pi cumple los límites de [RNF-04](#rnf-04-la-pi-no-se-ahoga) al final. Meta **no verificada**.
- **Viene de:** caso de uso CU-01; revisión de requisitos del 17 dic 2026. **Hito:** Feria.

### RNF-12 Seguro para el público
- **Qué:** la mandíbula y el cuello pueden apretar dedos. El público toca.
- **Se cumple cuando:**
  1. Hay un botón o interruptor de paro a la vista del expositor que corta la energía de los servos en menos de 1 s, sin apagar la Pi.
  2. La mandíbula no cierra con fuerza suficiente para apretar un dedo (se prueba con un lápiz: no lo retiene).
  3. Hay un cartel con «no tocar la boca ni el cuello».
- **Viene de:** caso de uso CU-01 (flujo 3a). **Hito:** H2 (se prueba con el firmware).

### RNF-13 Se opera sin teclado
- **Qué:** quien expone no tiene que saber programar.
- **Se cumple cuando:** una persona del equipo que no la programó la monta, la enciende y la deja funcionando en menos de 15 min siguiendo solo la guía del kit de `docs/demo/`, sin teclado ni terminal. **(Val)**
- **Viene de:** [cómo trabajamos](https://github.com/railab-usach/railab-servidor/blob/main/docs/metodologia.md), sección 6 (kits de demo). **Hito:** Feria.

### RNF-14 La cabeza solo se controla a sí misma
- **Qué:** por seguridad, la cabeza no mueve, enciende ni configura ningún otro proyecto del lab. Puede **contar** cómo funciona el péndulo, pero no controlarlo. Un modelo de lenguaje se equivoca y cualquiera puede hablarle, así que no se confía en lo que diga.
- **Se cumple cuando:**
  1. Los servicios de la cabeza solo pueden publicar en los temas MQTT `inmoov/…`, y el servidor de mensajes rechaza cualquier otro. Se prueba intentando publicar en un tema ajeno.
  2. El texto del modelo nunca se ejecuta como orden: los gestos salen de una lista cerrada escrita en el código.
  3. A 60 formas distintas de pedirle que controle otro equipo, responde que no puede en las 60. Con 10 no basta: 0 fallas en 10 todavía permite hasta 26 % ([por qué](plan-de-pruebas.md#para-no-engañarnos)).
- **Viene de:** decisión de Camilo (18 dic 2026), después de que el robot dijo que controlaba el péndulo ([medición](estado-del-arte/conocimiento-y-memoria.md#por-qué-decía-que-controlaba-el-péndulo)). **Hito:** siempre.

### RNF-15 Conversa sin internet
- **Qué:** todo lo que el robot necesita para conversar corre en el servidor del lab (servidor 1). No depende de internet, de otro servidor ni de una GPU ajena: si están, solo aceleran.
- **Se cumple cuando:** con el servidor 1 junto a la cabeza, en una red propia y sin internet, se encienden desde cero y conversan sin que nadie toque la configuración. Se repite después de un corte de luz.
- **Hoy no se cumple:** los servicios escuchan solo en la dirección de Tailscale ([detalle](plan-de-ia.md#lo-que-hoy-impide-llevarlo-a-una-feria)).
- **Viene de:** pedido de Camilo (18 dic 2026). Complementa [RNF-03](#rnf-03-si-se-corta-la-red-no-se-congela), que supone el servidor en el lab. **Alcance:** el servidor 1 puede viajar a la feria o quedarse en el lab, y los dos modos tienen que funcionar ([cómo](plan-de-ia.md#dos-formas-de-ir-a-una-feria)). Este requisito vale para el primero; en el segundo manda RNF-03. **Hito:** Feria.

## Cómo se cambia un requisito
Un requisito no se cambia en silencio. Si un criterio es imposible o no tiene sentido, dilo en el issue de la tarea y quien coordina actualiza esta página en un PR, con la medición que lo justifica en la bitácora. Si el cambio altera una decisión, va un ADR nuevo.

Relacionado: [hoja de ruta](hoja-de-ruta.md) · [decisiones](decisiones/README.md) · [especificaciones](especificaciones/README.md) · Up: [documentación](README.md)
