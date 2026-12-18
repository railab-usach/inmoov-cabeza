---
title: "Simulador en el navegador: ojos, oídos y voz con el servidor del lab"
date: 2026-12-18
tags: [bitacora, simulador, voz, vision, E2-2, E3]
---
# 18 dic 2026 · Simulador de la cabeza en el navegador

**Resultado:** desde una página web, la cámara del computador hace de ojos y el micrófono y el parlante, de oídos y voz. El gemelo mira la cara que ve y la boca se mueve con la voz del robot, que responde en español. Todo corre en `hp-node-01`, solo con CPU ([ADR-0013](../decisiones/0013-simulador-en-el-navegador.md)). El robot tarda una mediana de **7,9 s** en empezar a responder (9 turnos con voces sintéticas): la meta de 3 s no se alcanza sin GPU, y lo que más pesa es el LLM.

```mermaid
flowchart LR
  N["Navegador<br/>(cámara y micrófono falsos:<br/>foto y preguntas grabadas)"] -- "túnel SSH a 127.0.0.1:8092" --> C["Caddy"]
  C --> B["borde: YuNet → mirada → mezclador"]
  C --> V["voz: VAD → Smart Turn → Parakeet → qwen3:1.7b → Piper"]
  B -- "inmoov/servos/pose" --> G["gemelo"]
  V -- "inmoov/estado, inmoov/expresion" --> G
```

## Cómo se probó
1. Se levantaron los tres contenedores (`borde`, `voz`, `web`) en una copia aparte del repo en el servidor, con `docker compose up -d --build` en `servidor/simulador/`.
2. Se abrió la página por un túnel SSH (`ssh -N -L 18092:127.0.0.1:8092 …`) en el navegador integrado de Claude Code.
3. En lugar de la cámara y el micrófono, se inyectaron una foto con una cara (un `canvas`) y preguntas grabadas con la voz de Piper `es_MX-ald-medium`. **Por eso todo lo de voz está medido con voces sintéticas, no con personas.** Para repetir la medición (por ejemplo, con la GPU de norea-node): `servidor/simulador/herramientas/voces_de_prueba.py` graba las preguntas y `medir_turnos.js`, pegado en la consola del navegador, hace las rondas; los pasos están al inicio de este último.

## Qué se midió
| Medida | Valor | Cómo |
|---|---|---|
| Visión: cuadros procesados | 8 por segundo (la página manda hasta 10) | Contador de la página |
| YuNet por cuadro en el Xeon | 15,5 ms con 1 hilo; 4,7 ms con 4 | Prueba suelta en el servidor, fuera del repo |
| Voz a texto: palabras mal | Parakeet 11,1 %; Whisper small 19,4 %; Moonshine 31,9 % | 24 frases de 3 voces sintéticas ([estado del arte](../estado-del-arte/simulador-voz-y-vision.md#voz-a-texto-la-medición-18-dic)) |
| Voz a texto: tiempo por frase | Parakeet 712 ms; Whisper 6595 ms; Moonshine 420 ms (medianas) | La misma prueba, 4 hilos |
| Texto a voz (Piper davefx) | 1 s de voz en 0,08 s | Prueba de humo dentro del contenedor |
| LLM `qwen3:1.7b` con «thinking» | 80 tokens sin una palabra de respuesta | API estándar de Ollama, desde el servidor |
| LLM sin «thinking» | primer token en 0,12–0,87 s | La misma prueba con `reasoning_effort: none` |
| Primer turno de voz (antes de los arreglos) | 18,2 s | Log de la voz: 3 s esperando a Smart Turn, 11,3 s del LLM leyendo el prompt en frío, 3,2 s armando la primera oración |
| **Turno de voz final:** desde que la persona calla hasta que el robot habla | **mediana 7,9 s** (5,7–8,7 s), 9 turnos | Log de la voz («Latencia del turno») y la página; en el navegador, 7,8 s |
| Turno con el filtro de eco y emojis (segunda corrida, 11:42) | mediana 7,7 s (5,7–9,0 s), 9 turnos; esta vez el modelo no repitió la pregunta ni puso emojis, y el filtro no agregó espera | Log de la voz y la página |
| Desglose del turno final | Smart Turn esperó 1,5 s en 3 de 9; Parakeet 1,2–1,4 s por tramo; LLM 2,3–4,9 s hasta la primera palabra; primera oración 0,7–2,2 s; Piper 0,2–0,5 s | Log DEBUG de la voz |
| CPU del servidor en la conversación | 2,4 de 4 núcleos en promedio; 100 % mientras responde el LLM (~3,6 núcleos solo él) | `top` cada 1 s |
| Secuencia de estados | escuchando → pensando → hablando → atención en los 9 turnos | `mosquitto_sub` sobre `inmoov/estado` e `inmoov/expresion` |
| Mandíbula | salió de reposo solo mientras hablaba el robot (de 90° a 135°) | `inmoov/servos/pose` |

## Qué se arregló por lo medido
- **El LLM pensaba sin hablar:** se apagó el «thinking» con `reasoning_effort: none`.
- **El primer turno tardaba 11 s en el LLM:** el servicio precarga el modelo con el prompt de sistema al encender y cada 4 min, para que Ollama reutilice esa parte.
- **Smart Turn dudaba con una pregunta y esperaba 3 s:** el máximo de silencio bajó a 1,5 s (`FIN_TURNO_MAX_S`).
- **El LLM respondía «Te llamo InMoov» y repetía la pregunta:** se reescribió el prompt. Unos ejemplos con formato «Persona:/Tú:» lo empeoraron (los copiaba); quedaron reglas directas: su nombre, no repetir lo que dijo la persona y pedir que repita si no tiene sentido.
- **El robot repetía la pregunta o ponía emojis, aunque el prompt lo prohíbe** («¿Qué hay en el laboratorio? 🧪🔧»): se probó dar ejemplos como turnos de conversación y fue peor (más eco). Quedó un filtro fijo entre el LLM y la voz (`voz/limpieza.py`, 15 pruebas): quita los emojis y, si la primera oración repite seguido dos o más palabras de la persona, no la dice. Como limpia lo que queda en el historial, el modelo no ve sus ecos anteriores. En la prueba del arnés (12:01) actuó en 2 de 3 turnos: a «Pues papayar» le quitó el eco y dejó «¿Qué te gustaría saber?»; a «¿Qué hay en el laboratorio?» la respuesta era solo eco y el robot dijo el respaldo («Perdona, no sé qué responder a eso.»), sin agregar espera.
- **El VAD partía «¿cómo te llamas?» a la mitad** y el pedazo salía como «Motería más»: la pausa que cierra un tramo pasó de 0,2 a 0,3 s (`VAD_PAUSA_S`). Con 0,2 s pasó en 2 de 3 pruebas; con 0,3 s, en ninguna.
- **Moonshine entendía mal:** «Oda» por «Hola», «inmod» por «InMoov»; se cambió a Parakeet.
- **La cara de «pensando» se encendía en la pausa de una coma:** ahora se enciende cuando termina el turno, a los 0,3 s de que la persona calló.
- **El registro guardaba lo que decía la persona** (nivel DEBUG), y la página promete que nada se graba: el nivel por defecto quedó en INFO.
- **El contenedor no llegaba a Ollama:** el firewall del servidor no deja pasar la red de Docker hacia la IP de Tailscale. Los tres servicios usan la red del servidor y escuchan solo en `127.0.0.1`.

## Pendiente
1. Probar con personas: 20 turnos con 3 voces reales (meta: mediana menor que 3 s).
2. Repetir el turno con el LLM en la GPU de norea-node (`LLM_BASE_URL`), cuando esté libre, y probar ahí un modelo de 4B, que debería repetir menos la pregunta (**no verificado**).
3. Si se queda en CPU: un servicio LLM propio que arme el texto del modelo a mano, para que Ollama no vuelva a leer el historial en cada turno (ahorro estimado de 2–3 s, **no verificado**).
4. Medir el desfase real entre la boca del gemelo y el sonido (RF-08): **no verificado**.
5. HTTPS en la red del lab con `tailscale serve`, para entrar sin túnel SSH: necesita el OK de Camilo.
6. Probar el borde (YuNet y mezclador) en la Pi 3B.

Up: [bitácora](README.md)
