---
title: "Estado del arte: simular la cabeza con el navegador (ojos, oídos, voz e IA)"
date: 2026-12-18
tags: [estado-del-arte, simulador, voz, vision, mirada, E2-2, E3]
nivel: publico
---
# Estado del arte: simular la cabeza con el navegador

**En una frase:** los robots sociales de hoy conversan con una cadena de cuatro pasos (detectar que la persona terminó de hablar, pasar la voz a texto, pensar, hablar) y miran con capas: un cuello lento y unos ojos rápidos. Aquí se revisa qué cabe en el servidor del lab, un Xeon E5-1607 de 4 núcleos **sin AVX2 ni GPU**, para simular la cabeza completa usando la cámara, el micrófono y el parlante de un computador cualquiera ([ADR-0013](../decisiones/0013-simulador-en-el-navegador.md)).

## Cómo se arma (el diagrama primero)
```mermaid
flowchart LR
  subgraph Oir["Turno de voz (servidor)"]
    A["Micrófono del navegador<br/>16 kHz"] --> VAD["VAD Silero<br/>¿hay voz?"]
    VAD --> ST["Smart Turn v3.2<br/>¿terminó la frase?"]
    ST --> STT["Voz a texto"]
    STT --> LLM["LLM (qwen3:1.7b)"]
    LLM -->|"oración por oración"| TTS["Piper"]
  end
  TTS --> P["Parlante del navegador"]
  P -. "volumen → mandíbula" .-> Boca
  subgraph Mirar["Mirada (borde)"]
    C["Cámara del navegador"] --> Y["YuNet: caras"] --> S["Seguimiento"] --> At["Atención<br/>(< 1,5 m)"] --> M["Cuello lento + ojos rápidos"]
    M --> Boca["Mezclador de capas"]
  end
```

## Qué se hace hoy → qué cabe en nuestro hardware
| Lo que se hace hoy | ¿Cabe en `hp-node-01` (y después en la Pi 3B)? | Por qué |
|---|---|---|
| Agentes de voz en cascada con un *framework* (Pipecat, LiveKit Agents) que maneja turnos, *streaming* e interrupciones | **Sí** (Pipecat 1.19.0) | Corre en CPU; se importó sin errores de instrucciones en el Xeon sin AVX2 (18 dic) |
| Audio por WebRTC entre navegador y servidor | **No por ahora** | Pide UDP e ICE (no pasan por el túnel) y el extra `webrtc` de Pipecat fija OpenCV < 5; se usa WebSocket, como hará la Pi |
| Fin de turno con un modelo que escucha la entonación (Smart Turn v3.2, 8 MB) además del silencio | **Sí** | Corre en CPU y su README lista el español entre sus 23 idiomas; su precisión en español: **no verificada**. En la prueba dudó con una pregunta de voz sintética y esperó su máximo de silencio, así que se bajó de 3 a 1,5 s |
| Voz a texto local: Whisper, Parakeet, Moonshine | **Sí: Parakeet v3** | 11 % de palabras mal y 0,7 s por frase en el Xeon; Whisper small tardó 6,6 s por frase y Moonshine se equivocó en un tercio de las palabras (medición de abajo) |
| LLM de 1–2 mil millones de parámetros en CPU | **Sí, pero lento** | `qwen3:1.7b` escribe 7–9 tokens/s y lee lo nuevo de cada turno en 2–5 s (medición de abajo). El modo «thinking» gasta 80 tokens sin decir nada: se apaga. El primer prompt en frío tarda 11–12 s: se precarga al encender |
| Voz con Piper (VITS en ONNX) | **Sí, sobra** | Genera 1 s de voz en 0,08 s (RTF 0,08), medido |
| Detección de caras YuNet | **Sí** | 15,5 ms por cuadro con 1 hilo (65 cuadros/s) en el Xeon; en la Pi 3B: **no verificado** |
| Mirada: cuello lento y ojos rápidos que compensan (iCub, Disney) | **Sí** | El cuello llega al 95 % en ~0,8 s (el iCub usa 0,75 s); los ojos van al objetivo y se quedan con lo que el cuello aún no gira |
| El párpado superior sigue al ojo cuando mira abajo | **Sí** | Una suma en dos servos por paso |
| Parpadear con los cambios grandes de mirada | **Sí** | Saltos de más de 33° disparan un parpadeo |
| Boca desde el texto (MyRobotLab `MouthControl`) o desde el audio | **Desde el audio** | El volumen se mide en el navegador cada 33 ms y la boca sale 100 ms antes que el sonido |

## Voz a texto: la medición (18 dic)
Se midió con 24 frases cortas (8 frases × 3 voces de Piper: `es_MX-ald`, `es_ES-sharvard`, `es_AR-daniela`) en un contenedor del servidor, todo en CPU con 4 hilos. **Las voces son sintéticas: con personas el error puede ser otro (no verificado).**

| Motor | Palabras mal (WER) | Tiempo por frase (mediana / máx.) | RTF | Carga | Licencia |
|---|---|---|---|---|---|
| **Parakeet TDT 0.6B v3 int8** (sherpa-onnx) | **11,1 %** (8 de 72) | 712 / 1052 ms | 0,38 | 2,4 s | CC-BY-4.0 |
| Whisper small int8 (faster-whisper, *beam* 1) | 19,4 % (14 de 72) | 6595 / 11 190 ms | 3,59 | 34,1 s | MIT |
| Moonshine small-streaming es | 31,9 % (23 de 72) | 420 / 663 ms | 0,22 | 0,4 s | Comunitaria, no comercial |

- **Lo que falló en los tres:** «parpadear» (ninguno lo entendió con las voces de México y Argentina), la sigla «PID» y el «Hola» suelto.
- **Errores raros:** Parakeet contestó una vez en ruso («Пес, папа Яр»: adivina el idioma entre 25), y Whisper escribió «¡Suscríbete!» para un «Hola» suelto. El servicio descarta transcripciones con letras que no son latinas.
- **Conclusión:** Parakeet por defecto. Tarda 0,3 s más que Moonshine por frase, pero se equivoca en un tercio de las palabras y no trae la licencia no comercial. Whisper small no cabe en esta CPU para conversar.

## El LLM en la CPU del servidor: la medición (18 dic)
`qwen3:1.7b` (Q4_K_M) en el Ollama 0.40.16 de `hp-node-01`, sin «thinking», con el borde y la voz corriendo, en una conversación de 4 preguntas:

| Medida | Valor |
|---|---|
| Leer lo nuevo de cada turno | 1,9 s en el primero; 4,0–5,1 s desde el segundo |
| Escribir | 7–9 tokens/s (11 con `qwen3:0.6b`) |
| Leer el prompt de sistema en frío (~230 tokens) | 11–12 s: por eso se precarga al encender y cada 4 min |
| CPU mientras responde | el LLM ocupa ~3,6 de los 4 núcleos (`top`) |

- **Por qué crece desde el segundo turno:** la plantilla de qwen3 en Ollama agrega « /no_think» solo a la última pregunta y no repite el bloque vacío de «thinking» en las respuestas anteriores. El texto deja de coincidir con el que Ollama tenía guardado, y vuelve a leer la respuesta anterior a ~10–20 tokens/s. Reescribir el historial desde fuera casi no ayudó (3,6–4,7 s), y Ollama 0.40 guardó su propia plantilla en vez de la que se le pasó.
- **Lo que sí funciona:** con el texto armado a mano (modo `raw`), el modelo responde directo. Un servicio LLM propio que arme ese texto ahorraría unos 2–3 s por turno (**no verificado** de punta a punta).
- **`qwen3:0.6b`:** 40 % más rápido, pero repite la pregunta y no contesta lo del laboratorio. Se queda el 1.7b, con ejemplos en el prompt («Me llamo InMoov…»), que corrigieron «Te llamo InMoov».
- **Conclusión:** en esta CPU el turno no baja de unos 5 s. La meta de 3 s pide la GPU de norea-node (se cambia solo `LLM_BASE_URL`) o ese servicio propio.

## Lo que hacen otros
- **Disney Research (Pan et al. 2020):** mirada por capas que se subsumen, con una cámara de 105° × 58° y control a 100 Hz.
- **iCub (Roncone et al. 2016):** controlador de mirada con cuello y ojos; por defecto el cuello tarda 0,75 s y los ojos 0,25 s (`neckTrajTime`, `eyesTrajTime` del módulo `iKinGazeCtrl`), y los ojos compensan el giro de la cabeza.
- **Ishi et al. 2012:** mueven los labios de un androide a partir de los formantes de la voz, con ventanas de 32 ms cada 10 ms (resumen). Nosotros usamos solo el volumen, que alcanza para un servo de mandíbula.
- **MyRobotLab (InMoov):** `MouthControl` abre y cierra la boca por cada sílaba del texto, no por el audio.
- **El código anterior del lab** (ADR-0007): `qwen3:1.7b` sin «thinking» y la respuesta oración por oración, igual que aquí.

## Las cifras que usa el código
| Parámetro | Valor | De dónde sale |
|---|---|---|
| Campo de visión de la cámara | 60° × 45° | Típico de una webcam de notebook; se ajusta con `CAMARA_HFOV_GRADOS` (**no verificado** por cámara) |
| Distancia para prestar atención | 1,5 m | Diseño (RF-13); con `ANCHO_CARA_M` = 0,15 m |
| Tiempo del cuello al 95 % | ~0,8 s (ωn = 6 rad/s, amortiguamiento crítico) | iCub: 0,75 s |
| Velocidad máxima del cuello | 60 °/s | Diseño, bajo los 600 °/s del MG90S sin carga |
| Salto que dispara un parpadeo | 33° | Evinger et al. 1994: el músculo que cierra el párpado se activó en el 97 % de las sacadas de más de 33° (resumen, EMG; no dice que todas fueran parpadeos completos) |
| Párpado que sigue al ojo | 0,9 hacia abajo, 0,5 hacia arriba | Becker & Fuchs 1988 (el párpado acompaña al ojo); los factores son de diseño (**no verificados**) |
| Adelanto de la boca | 100 ms (0–300 en la página) | ITU-R BT.1359: un atraso del sonido se nota desde ~125 ms y un adelanto desde ~45 ms; van Wassenhove et al. 2007: la integración audiovisual tolera de −30 a +170 ms |
| Boca: subida / bajada / sin datos | 30 ms / 80 ms / 0,3 s | Diseño para un servo |
| Cara de «pensando» | a los 0,3 s sin respuesta | ADR-0007 |
| VAD: confirmar inicio y fin de voz | 0,2 s y 0,2 s | Valores de Pipecat 1.19 |
| Fin de turno, máximo de espera si Smart Turn duda | 1,5 s | Diseño (Pipecat trae 3 s); medido: con 3 s, un turno esperó 3 s de más |

## Pendientes que salen de aquí
1. **Medir con personas:** 20 turnos con 3 voces reales (la meta de RNF-05 y del ADR-0007). Todo lo de voz se midió con voces sintéticas.
2. **Medir el turno con la GPU de norea-node** (cambiando `LLM_BASE_URL`) cuando esté libre: en la CPU del servidor la mediana fue 7,9 s.
3. **Medir el desfase real boca–voz** en el visor (RF-08): **no verificado**.
4. **Probar YuNet y el mezclador en la Pi 3B** ([RNF-04](../requisitos.md)).
5. **HTTPS para el lab** (`tailscale serve`), si Camilo lo aprueba, para entrar sin SSH.

## Fuentes
Los DOI se verificaron en Crossref o DataCite el 18 dic 2026. Las cifras salen del resumen o de la documentación, según se indica.

| Fuente | DOI o enlace | Qué aporta |
|---|---|---|
| Pan et al. 2020, IROS (Disney Research) | [10.1109/iros45743.2020.9341297](https://doi.org/10.1109/iros45743.2020.9341297) | Mirada realista e interactiva por capas |
| Roncone et al. 2016, RSS | [10.15607/RSS.2016.XII.022](https://doi.org/10.15607/RSS.2016.XII.022) | Controlador de mirada de 6 GDL del iCub (cuello + ojos) |
| Becker & Fuchs 1988, *J. Neurophysiol.* | [10.1152/jn.1988.60.4.1227](https://doi.org/10.1152/jn.1988.60.4.1227) | El párpado acompaña al ojo en la mirada vertical |
| Evinger et al. 1994, *Exp. Brain Res.* | [10.1007/BF00227203](https://doi.org/10.1007/BF00227203) | El cierre del párpado acompaña a las sacadas grandes: EMG en el 97 % de las de más de 33° (resumen, PMID 7813670) |
| Ishi et al. 2012, IROS | [10.1109/iros.2012.6385795](https://doi.org/10.1109/iros.2012.6385795) | Labios de un androide desde los formantes de la voz |
| van Wassenhove, Grant & Poeppel 2007, *Neuropsychologia* | [10.1016/j.neuropsychologia.2006.01.001](https://doi.org/10.1016/j.neuropsychologia.2006.01.001) | Ventana temporal de integración audio-visual del habla |
| ITU-R BT.1359-1 (1998) | [itu.int](https://www.itu.int/rec/R-REC-BT.1359/en) | Desfase sonido–imagen que se nota y que se acepta en TV |
| Wu, Peng & Yu 2023, *Machine Intelligence Research* (YuNet) | [10.1007/s11633-023-1423-y](https://doi.org/10.1007/s11633-023-1423-y) | Detector de caras de milisegundos |
| Jeffries et al. 2024 (Moonshine) | [10.48550/arXiv.2410.15608](https://doi.org/10.48550/arXiv.2410.15608) | Voz a texto para transcripción en vivo |
| Radford et al. 2022 (Whisper) | [10.48550/arXiv.2212.04356](https://doi.org/10.48550/arXiv.2212.04356) | Voz a texto robusta, multilingüe |
| Pipecat 1.19.0 y Smart Turn | [github.com/pipecat-ai](https://github.com/pipecat-ai/pipecat) (BSD-2-Clause) | Turno de voz y fin de turno |
| Parakeet TDT 0.6B v3 | [huggingface.co/nvidia/parakeet-tdt-0.6b-v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) (CC-BY-4.0) | Voz a texto en 25 idiomas europeos |
| Piper | [github.com/OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) (GPL-3.0-or-later) | Texto a voz |
| Licencia de Moonshine (no inglés) | [moonshine.ai/license](https://www.moonshine.ai/license) | Moonshine AI Community License, 15 jun 2025 |
| iCub `iKinGazeCtrl` | [robotology.github.io](https://robotology.github.io/robotology-documentation/doc/html/group__iKinGazeCtrl.html) | Tiempos por defecto del cuello y los ojos |

## Palabras
- **VAD:** detector de voz. **Smart Turn:** modelo que, por la entonación, adivina si la persona terminó o solo hizo una pausa.
- **RTF (factor de tiempo real):** segundos de cálculo por segundo de audio. Bajo 1 es más rápido que el habla.
- **WER:** porcentaje de palabras mal reconocidas.
- **Half-duplex:** o se habla o se escucha, no las dos a la vez.
- **Prompt de sistema:** las instrucciones fijas que el LLM lee antes de cada conversación.

Relacionado: [ADR-0013](../decisiones/0013-simulador-en-el-navegador.md) · [ADR-0007](../decisiones/0007-voz-y-conversacion.md) · [estado del arte de la animación](animacion-en-reposo.md) · Up: [estado del arte](README.md)
