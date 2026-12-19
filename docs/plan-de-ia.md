---
title: "Plan de la inteligencia del robot: qué sistemas montar y cómo elegirlos"
date: 2026-12-18
tags: [plan, ia, llm, rag, memoria, evaluacion, E3, E4]
nivel: publico
---
# Plan de la inteligencia del robot

**En una frase:** el robot contesta con un **libro de respuestas** revisado por personas y usa el modelo de lenguaje solo cuando el libro no alcanza. Todo corre en el servidor del lab, sin GPU y sin servicios de internet. **Esto es planificación: nada de lo que sigue está construido.** Las pruebas que deciden están en el [plan de pruebas](plan-de-pruebas.md), y cómo se arma, en el [montaje](montaje.md).

## Cómo quedaría
```mermaid
flowchart TD
  V["Micrófono<br/>lo que dijo la persona"] --> B["1 · Libro de respuestas<br/>busca la pregunta más parecida"]
  H["Proyecto del que<br/>venían hablando"] --> B
  B --> U{"¿Calza?"}
  U -- "claro" --> F["Dice la respuesta escrita<br/>con audio ya grabado"]
  U -- "entre dos" --> D["«¿Preguntas por el péndulo<br/>o por la cabeza?»"]
  U -- "no" --> N["«Eso no lo sé todavía»"]
  U -- "charla" --> L["2 · Modelo de lenguaje"]
  L --> C{"3 · Revisión"}
  C -- "bien" --> S["Voz"]
  C -- "mal" --> N
  F --> S
  D --> S
  N --> S
```

**Qué cambió respecto de la versión anterior:** la «puerta» y la «búsqueda» eran dos piezas y ahora son una. «¿Quién eres?», «¿puedes mover el péndulo?», «hola» y «¿qué motor usa?» son todas preguntas con respuesta escrita.

## El límite del hardware
| | Servidor 1, `hp-node-01`: **la base del diseño** | GPU de norea-node: opcional y temporal |
|---|---|---|
| Procesador | Xeon E5-1607 de 2012: 4 núcleos, **con AVX, sin AVX2** | GTX 1060 de 6 GB |
| Memoria libre | ~13 GB | 8 GB en total |
| Leer / escribir | 23 / 9–11 tokens por segundo con el modelo solo; 7–9 al escribir con todo encendido (`qwen3:1.7b`, medido) | ~580 / 29 (`qwen3.5:4b`, medido) |

**La cuenta que manda el diseño.** El [RNF-05](requisitos.md#rnf-05-responde-rápido) pide una mediana bajo 3 s y el 90 % de los turnos bajo 5 s:

| Camino | Entender la voz | Pensar | Empezar a hablar | Total |
|---|---|---|---|---|
| Respuesta escrita | 1,5–1,7 s (medido) | menos de 0,7 s (tope) | ~0 s con audio grabado | **~2,4 s** |
| Modelo, con 120 tokens nuevos | 1,5–1,7 s (medido) | ~5 s solo en leer (calculado) | 1–2 s | **~8 s** |

Para cumplir, **9 de cada 10 preguntas tienen que resolverse sin el modelo**. Esa es la apuesta principal, y se prueba primero.

## 1 · El libro de respuestas
Un modelo grande, fuera de línea, propone las fichas a partir de los documentos del lab. Una persona las revisa.

| Parte de la ficha | Para qué | Regla |
|---|---|---|
| Respuesta corta | Es lo que se dice | 20 a 35 palabras, una idea por oración, pocos números |
| «¿Te cuento más?» | Segundo nivel | Otro tanto, solo si la persona quiere |
| Preguntas | Es lo que se busca | 5 a 8, distintas entre sí y como habla la gente |
| Datos con su cita | Revisión y tabla de datos | La cita tiene que existir, tal cual, en el documento |
| Qué no responde | Evita que calce por error | «precio», «autor» |
| Origen y fecha | Saber si está vieja | Si cambia esa sección del documento, la ficha queda por revisar |
| Expresión | [RF-10](requisitos.md) sin depender del modelo | Una por ficha |

**Ejemplo:** *«Es un brazo con una hélice que se sostiene en el ángulo que le pides. Un sensor mide la inclinación y un Arduino corrige la fuerza del motor.»*

- **Cuidado al crearlas con un modelo:** resumir sin revisar falló gravemente en 53–60 % de las respuestas de un estudio (WiCER). En nuestro péndulo hay una trampa real: el documento dice que eligió la combinación «de menor costo», y es un costo matemático, no plata.
- **«¿Cuántos proyectos hay?» o «¿cuál es el más caro?»** no se buscan: salen de la tabla de datos, por código.
- **«¿Y quién lo hizo?»** hereda el proyecto de la última respuesta.

### Cómo se busca
| Variante | A favor | En contra |
|---|---|---|
| **Por palabras** (BM25 en español) | Instantánea; acierta con nombres exactos | No entiende sinónimos; sufre si la voz se transcribe mal |
| **Por significado** (`bekko-a25m` o `granite-embedding-97m`) | Entiende frases nuevas | Confunde preguntas parecidas |
| **Las dos juntas** | Una cubre lo que falla la otra | Dos piezas; el límite del «no sé» es más difícil de fijar |
| **Rival: todas las fichas fijas en el contexto** | Sin buscador | Siempre responde el modelo, con su demora y sus inventos |

- **El caso más parecido que encontramos** tiene 50 preguntas tipo con 10 formas de decir cada una. Por significado, comparar con el **promedio** de las formas acertó 92 % y comparar con la forma más cercana, 86 %. Solo por palabras, 89 %; las dos juntas, 90 %. Un reordenador casi no agregó (91 %), así que **sale del plan** hasta que haga falta. Las diferencias son chicas: la más simple puede bastar.
- **Cuándo decir «no lo sé»:** con el puntaje y la distancia a la segunda ficha. En ese estudio aceptó 85 % de las preguntas válidas y ninguna de 60 ajenas.
- **Sobre las fichas fijas:** la evidencia es mixta. En WiCER el contexto fijo **ganó** con 30 artículos curados y **perdió** con 80 documentos sin curar, con un modelo más grande que el nuestro. No está demostrado que unas pocas fichas saturen al modelo: se mide.
- **Embeddings:** siguen vigentes; lo que quedó corto es usarlos solos. Grafos como GraphRAG no superan a una búsqueda simple en preguntas de datos.

## 2 · El modelo de lenguaje
**¿Usamos el mejor posible en el servidor 1?** `qwen3:1.7b` es una buena elección, pero no está demostrado que sea la mejor. En español, ninguno de su tamaño le gana con claridad (EuroEval).

**Velocidad medida en `hp-node-01`** (18 dic 2026; misma ficha, 3 preguntas por modelo, una vez cada una):

| Modelo ya instalado | Lee (tokens/s) | Escribe (tokens/s) | 120 tokens nuevos + 25 de respuesta (calculado) |
|---|---|---|---|
| `qwen3:0.6b` | 53 | 16–19 | ~4 s |
| **`qwen3:1.7b`** (el actual) | 23 | 9–11 | ~8 s |
| `qwen3:4b-instruct-2507` | 16 | 5 | ~12 s |
| `qwen3.5-instruct:4b` | 14 | 5–6 | ~13 s |

**Rivales, si las pruebas culpan al modelo:**
- **Qwen3-4B-Instruct-2507:** ya está instalado y en un estudio de 94 ataques para hacerlo desobedecer, un Qwen3 de 4B no cayó en ninguno; el de 1.7B cayó en 67.
- **LFM3-1.7B:** más rápido en otro procesador, pero a veces razona aunque se le apague. Sin datos en español.
- **De reserva:** Gemma 4 E2B y Granite 4.2 3B. **Descartados:** LFM2.5-1.2B (lee mal en español) y Ministral 3 3B (inventa mucho al resumir).

### Cómo se le habla
Hoy las instrucciones tienen unas diez reglas, y eso es demasiado. Un modelo de 2B cumplió **todas** las reglas a la vez 80 % de las veces con una, 36 % con tres y 8 % con cinco.

| Hoy | Debería ser | Por qué |
|---|---|---|
| ~10 reglas | 4 o 5; el resto lo hace el código | Se olvida de las demás |
| «No controlas…» | Lista en positivo: «miras, parpadeas y conversas» | Nombrar lo prohibido lo activa |
| Ejemplo «Sí, puedo.» | Sin ejemplos | Los modelos chicos los copian tal cual |
| «péndulo invertido» en las instrucciones | El péndulo vive en su ficha | Además está mal: es un brazo con hélice |
| Temperatura 0,6 y *top-p* 0,95 | 0,7 y 0,8 | Los actuales son los que Qwen recomienda **para razonar**, y lo usamos sin razonar |

**Un ahorro que ya conocíamos:** desde el segundo turno se relee la respuesta anterior por cómo Ollama arma el texto. Armarlo nosotros ahorraría 2–3 s por turno (**no verificado** de punta a punta).

## 3 · Revisión y seguridad
- **Números y nombres:** lo que diga el modelo tiene que estar en la ficha. Compara «veinte» con «20».
- **No preguntarle al modelo si está seguro:** en un estudio con cinco modelos, su confianza casi no distingue si la pregunta tiene respuesta.
- **La cabeza no controla nada que no sea ella misma** ([RNF-14](requisitos.md#rnf-14-la-cabeza-solo-se-controla-a-sí-misma)). **Hoy falta:** el servidor de mensajes del gemelo acepta a cualquiera.

## 4 · Oír bien en una feria
Si no se entiende la pregunta, lo demás da lo mismo.

- **Parakeet, el que usamos, ya está medido en español chileno:** se equivoca en 2,9 % y 4,4 % de las palabras en lecturas limpias, y en 16,4 % en un conjunto más difícil. Con ruido: sin dato.
- **El riesgo son los nombres.** En un estudio, los nombres mal transcritos explicaron 87–96 % de las caídas, y arreglarlos después recuperó poco. En nuestra prueba, «PID» falló con los tres transcriptores.
- **Arreglos, del más barato al más caro:** agregar a la ficha las formas mal escritas; después, palabras clave en el transcriptor (sherpa-onnx lo permite desde 2026, con fallas reportadas).
- **Micrófono:** el [ADR-0010](decisiones/0010-audio-de-la-cabeza.md) propone un arreglo en la cabeza. Para ferias se prueba contra uno cercano, con botón.
- **Limpiar el ruido por software** empeoró la transcripción en el estudio que encontramos (probó un solo limpiador). No se agrega sin medir.
- **Si no entiende, lo dice.** Hoy, si la transcripción llega en otro alfabeto, se descarta en silencio.

## 5 · Memoria y trazas
- **Hilo de la charla:** se guardan los últimos 4 mensajes y el proyecto del que se habla. Sin resúmenes hechos por el modelo: pierden datos (0,43 contra 0,77 del historial completo en un estudio).
- **Personas:** después, en el hito H6, con una tabla propia y consentimiento firmado. Los visitantes se borran al final del día ([ADR-0008](decisiones/0008-identidad-y-privacidad.md)).
- **Trazas:** SQLite propio y sin el texto de visitantes: ficha usada, puntaje, tiempos y versión.

## Dos servidores
Se va a habilitar un segundo computador igual, con la misma memoria o un poco menos. Propuesta:

```mermaid
flowchart LR
  subgraph S1["Servidor 1 · el robot"]
    A["Voz, búsqueda, modelo,<br/>mensajes y página"]
  end
  subgraph S2["Servidor 2 · todo lo demás"]
    B["Gemelo 3D, otros proyectos,<br/>preparar fichas, pruebas, respaldos"]
  end
  G["GPU de norea<br/>opcional y temporal"]
  S1 -. "no depende de" .-> S2
  S1 -. "no depende de" .-> G
```

- **Regla:** el servidor 1 conversa solo. El 2 puede ayudar, pero si se apaga no se nota.
- **No conviene unir los dos para un solo modelo.** La herramienta de `llama.cpp` para eso se declara prueba de concepto, frágil e insegura, y no encontramos mediciones de una mejora en equipos como estos.
- **Docker Compose en cada uno, sin Swarm ni k3s por ahora.** Con dos computadores, Swarm no da respaldo real: si los dos mandan y cae uno, no se puede administrar nada; si manda uno, todo depende de él. Se revisa con tres o más. Docker Swarm **no está detenido**, como decía el [ADR-0005 del servidor](https://github.com/railab-usach/railab-servidor/blob/main/docs/decisiones/0005-orquestacion-cluster.md): tuvo 132 cambios en 2026, contra 33 en 2025.
- **La GPU se cambia a mano:** basta una dirección en la configuración (`LLM_BASE_URL`). Un desvío automático agrega una pieza, y al volver al servidor 1 el modelo partiría en frío (11–12 s).

### Dos formas de ir a una feria
El servidor 1 puede viajar o quedarse. Se preparan las dos y se elige en cada feria.

| | El servidor viaja | El servidor se queda en el lab |
|---|---|---|
| Conexión | Router propio, por cable | Tailscale, por el internet del recinto |
| Si falla el internet | No se nota | La cabeza sigue mirando y parpadeando, y avisa que está sin red; no conversa |
| Hay que llevar | El computador, su pantalla y el router | Solo la cabeza y un buen internet, ojalá con un celular de respaldo |
| El resto del lab | Se queda sin ese servidor | Sigue igual |
| Cuándo conviene | Recinto con mala red o sin red | Feria corta, con buena red ya probada |

**Cómo se logra con un solo programa:**
- Dentro del servidor, los servicios se hablan por direcciones locales, nunca por la de Tailscale. Así arrancan con o sin internet.
- La cabeza tiene una lista de direcciones: prueba primero la red local y después Tailscale. Cambiar de modo no exige tocar el código.
- Antes de abrir los mensajes a la red local hay que ponerles usuario y clave ([RNF-14](requisitos.md#rnf-14-la-cabeza-solo-se-controla-a-sí-misma)): en un recinto hay gente desconocida en la red.

### Lo que hoy impide llevarlo a una feria
El modelo, los mensajes y el gemelo **escuchan solo en la dirección de Tailscale** (revisado en la configuración del servidor). Sin internet, al encender, podrían no encontrarse entre ellos (**no verificado**: es la prueba X7). Además, los mensajes del robot viven dentro del gemelo y una imagen usa la versión `latest`. Hay que separar los mensajes, usar direcciones locales y fijar versiones ([RNF-15](requisitos.md#rnf-15-conversa-sin-internet)).

## Qué queda congelado
Se retoma solo si una prueba lo pide: reordenador, `mLateOn` y XProvence, GLiNER, LettuceDetect, Phoenix, desvío automático a la GPU, ajuste fino (LoRA) y sistemas de memoria como Mem0 o Letta. Tampoco se compran piezas: las 8 ranuras de memoria están ocupadas y un Xeon v2 sigue sin AVX2.

## Qué falta verificar
- Que 9 de cada 10 preguntas reales se respondan con el libro: es el supuesto más importante.
- Los tiempos calculados de esta página y la velocidad de los buscadores en el Xeon.
- Casi todos los estudios son en inglés y con otros modelos; varios de 2026 no tienen revisión de pares confirmada.

## Fuentes
| Tema | Fuentes |
|---|---|
| Contexto fijo contra búsqueda | WiCER, [2605.07068](https://arxiv.org/abs/2605.07068) |
| Preguntas por ficha, y búsqueda en español | [2405.12363](https://arxiv.org/abs/2405.12363) · MessIRve, [2409.05994](https://arxiv.org/abs/2409.05994) |
| Grafos | GraphRAG-Bench, [2506.05690](https://arxiv.org/abs/2506.05690) |
| Modelos de búsqueda | [bekko-a25m](https://huggingface.co/hotchpotch/bekko-embedding-v1-a25m) (MIT) · [granite-embedding-97m](https://huggingface.co/ibm-granite/granite-embedding-97m-multilingual-r2) (Apache 2.0) · [hs-rerank-1](https://huggingface.co/hindsight-ai/hs-rerank-1) (MIT) · [mLateOn](https://huggingface.co/lightonai/mLateOn) (Apache 2.0) · [XProvence](https://huggingface.co/naver/xprovence-reranker-bgem3-v2) (CC BY-NC-ND) |
| Libro de respuestas | Promedio de formas y umbral, [CEUR 4346](https://ceur-ws.org/Vol-4346/paper15.pdf) · preguntas reales contra inventadas, [2609.14579](https://arxiv.org/abs/2609.14579) · conteos, [2510.26205](https://arxiv.org/abs/2510.26205) · texto para la voz, [2409.14672](https://arxiv.org/abs/2409.14672) |
| Instrucciones | Muchas reglas, [2509.21051](https://arxiv.org/abs/2509.21051) · negaciones, [2601.08070](https://arxiv.org/abs/2601.08070) · copia de ejemplos, [2605.13538](https://arxiv.org/abs/2605.13538) · [ajustes de Qwen3](https://huggingface.co/Qwen/Qwen3-1.7B) · ataques, [2602.22242](https://arxiv.org/abs/2602.22242) · saber callar, [2607.08456](https://arxiv.org/abs/2607.08456) |
| Modelos de lenguaje | [EuroEval en español](https://euroeval.com/leaderboards/Monolingual/spanish/) · rechazo correcto, [2606.00683](https://arxiv.org/abs/2606.00683) · [tabla de invenciones de Vectara](https://github.com/vectara/hallucination-leaderboard) · [LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B) · [Qwen3-4B-Instruct-2507](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) · [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B-it-qat-q4_0-gguf) · [Granite 4.2 3B](https://huggingface.co/ibm-granite/granite-4.2-3b) · [prueba independiente en CPU](https://www.secondtalent.com/resources/lfm3-1-7b-review/) |
| Motor | [`sgemm.cpp` de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/ggml/src/ggml-cpu/llamafile/sgemm.cpp) · [OpenVINO 2026.4.0](https://github.com/openvinotoolkit/openvino/releases/tag/2026.4.0) · [sqlite-vec, issue 302](https://github.com/asg017/sqlite-vec/issues/302) |
| Robots con público | Centro comercial, [2503.06241](https://arxiv.org/abs/2503.06241) · museo marítimo, [2507.12273](https://arxiv.org/abs/2507.12273) · museo alemán, [2506.22466](https://arxiv.org/abs/2506.22466) |
| Voz | [Transcriptores en español chileno](https://huggingface.co/spaces/idsudd/open_asr_leaderboard_cl) · nombres mal transcritos, [2608.22872](https://arxiv.org/abs/2608.22872) · [palabras clave en sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/pull/3077) |
| Ruido | Limpiar empeora, [2512.17562](https://arxiv.org/abs/2512.17562) · [Parakeet v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) |
| Dos servidores | [swarmkit](https://github.com/moby/swarmkit) · [quórum en Swarm](https://docs.docker.com/engine/swarm/admin_guide/) · [RPC de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/rpc/README.md) · [proxy de Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) |
| Procesadores parecidos | [llama.cpp en equipos antiguos](https://www.mgroeber.de/benchmarking-llamacpp-on-legacy-hardware-2.html) |
| Memoria | [Narva](https://github.com/Hagraeso/narva-memory-bench) · SumOne, [2611.06445](https://arxiv.org/abs/2611.06445) · [2603.02473](https://arxiv.org/abs/2603.02473) · envenenamiento, [2606.04329](https://arxiv.org/abs/2606.04329) · robot Kim, [2607.24190](https://arxiv.org/abs/2607.24190) |
| Revisión y seguridad | [LettuceDetect](https://huggingface.co/KRLabsOrg/lettucedect-v2-mmbert-base) · [OWASP LLM Top 10 2026](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10) |
| Ajuste fino | [2405.05904](https://arxiv.org/abs/2405.05904) · RAFT, [2403.10131](https://arxiv.org/abs/2403.10131) |

Relacionado: [plan de pruebas](plan-de-pruebas.md) · [ADR-0014](decisiones/0014-conversacion-local.md) · [qué sabe el robot y qué recuerda](estado-del-arte/conocimiento-y-memoria.md) (conceptos y glosario) · [ADR-0007](decisiones/0007-voz-y-conversacion.md) · [etapas](etapas.md) · Up: [documentación](README.md)
