---
title: "Plan de la inteligencia del robot: qué sistemas montar y cómo elegirlos"
date: 2026-12-18
tags: [plan, ia, llm, rag, memoria, evaluacion, E3, E4]
nivel: publico
---
# Plan de la inteligencia del robot

**En una frase:** el modelo de lenguaje es chico y lento, así que el sistema que lo rodea tiene que hacer casi todo el trabajo: reconocer la pregunta, encontrar el dato exacto, entregarle poco texto y revisar lo que va a decir. Todo corre en el servidor del lab, sin GPU y sin servicios de internet. **Esto es planificación: nada de lo que sigue está construido y los experimentos no han partido.**

## Cómo quedaría
```mermaid
flowchart TD
  V["7 · Micrófono<br/>lo que dijo la persona"] --> E{"1 · Puerta<br/>¿qué tipo de pregunta es?"}
  E -- "quién eres, qué puedes hacer,<br/>pregunta frecuente" --> R["Respuesta ya escrita"]
  E -- "pregunta de un proyecto" --> B["2 · Buscar<br/>palabras + significado"]
  E -- "charla" --> L
  B --> U{"¿Hay una ficha<br/>que de verdad calce?"}
  U -- "no" --> N["«Eso no lo sé todavía»"]
  U -- "sí, calza claro" --> F["Leer la respuesta<br/>de la ficha, tal cual"]
  U -- "hay que combinar<br/>o seguir la charla" --> L["3 · Modelo de lenguaje"]
  F --> H
  M["4 · Memoria<br/>hilo de la charla y ficha de la persona"] --> L
  L --> C{"5 · Revisión por oración<br/>¿los números y nombres<br/>están en la ficha?"}
  C -- "sí" --> H["Voz"]
  C -- "no" --> N
  R --> H
  N --> H
  H -.-> T[("6 · Trazas")]
  T -.-> X["Examen<br/>150 preguntas"]
```

**El modelo es el último recurso.** Las respuestas escritas y las de las fichas son las más rápidas, pueden tener el audio ya grabado y no inventan.

## El límite del hardware
| | Servidor 1, `hp-node-01`: **la base del diseño** | GPU de norea-node: opcional y temporal |
|---|---|---|
| Procesador | Xeon E5-1607 de 2012: 4 núcleos, **con AVX, sin AVX2** | GTX 1060 de 6 GB |
| Memoria libre | ~13 GB | 8 GB en total |
| Leer / escribir | ~22 / 9–11 tokens por segundo (`qwen3:1.7b`, medido) | ~580 / 29 (`qwen3.5:4b`, medido) |

**Nada puede depender de la GPU.** Si está, acelera; si no está, el robot hace lo mismo más lento.

- **Leer es lo caro:** 200 tokens nuevos cuestan ~10 s en el Xeon. Por eso la precisión de la búsqueda vale más que la cantidad.
- **La meta de 3 s:** entender la voz ya toma 1,5–1,7 s desde que la persona calla (medido). Quedan ~1,4 s para pensar y hablar. En el Xeon eso alcanza para las respuestas escritas. Para las del modelo, probablemente no: por eso son el último recurso y llevan un gesto que haga natural la espera.
- **Sin AVX2 se caen varias herramientas:** OpenVINO (desde la 2026.4.0), KTransformers, `ik_llama.cpp` y las versiones nuevas de prueba de `sqlite-vec`. Hay que revisarlo antes de elegir cada pieza.

## Las capas, con sus variantes
**Control** es lo que hay hoy o lo más simple; toda variante tiene que ganarle.

### 1 · Puerta: reconocer el tipo de pregunta
| Variante | A favor | En contra |
|---|---|---|
| Control: todo va al modelo | Nada que construir | Dijo que controla el péndulo, 4 de 4 |
| Reglas escritas | Instantáneas y predecibles | No entienden frases nuevas |
| **Reglas + clasificador por significado** (`potion-multilingual-128M`) | Milisegundos; se entrena con 30–50 frases por tipo | Confunde preguntas parecidas: hay que entrenarlo con «¿controlas el péndulo?» y «¿cómo funciona el péndulo?» |
| El mismo modelo clasifica | Entiende más | Unos 3 s extra por turno |

### 2 · Conocimiento: preparar y buscar
**Preparar** importa más que buscar. Un modelo grande, fuera de línea, convierte los documentos en fichas de 60–120 tokens, cada una con 5–8 preguntas que responde y un enlace a su fuente. Cada ficha se revisa contra el original: en un estudio, compilar sin revisar perdió datos graves en 53–60 % de los casos (WiCER).

| Variante | Qué es | Costo en el Xeon (estimado) |
|---|---|---|
| Control 1: documentos crudos por palabras | Medido: acierta primero en 2 de 14 | Milisegundos |
| Control 2: todas las fichas fijas en el contexto | Simple; se degrada al crecer | 0,2 s si no cambian |
| **A · Fichas por palabras** | BM25 con recorte de terminaciones en español | Milisegundos |
| **B · Híbrida** (la favorita) | A + significado (`bekko-a25m` o `granite-embedding-97m`) + reordenador chico (`hs-rerank-1`) + umbral de «no sé» | 0,6–2 s |
| C · Ambiciosa | B con `mLateOn` y poda de texto (XProvence, licencia no comercial) | 7–12 s: solo con GPU |

**Por qué no dejar todo fijo:** funciona mientras es poco y bien curado (4,38 contra 4,08 de la búsqueda, sobre 5), pero al crecer queda por debajo porque la atención se diluye (WiCER). Nuestra prueba con tres fichas salió bien, pero son cuatro preguntas. Queda como control.

**Por qué no un grafo (GraphRAG, LightRAG):** en preguntas de datos no superan a una búsqueda con reordenador y gastan muchos más tokens. Se revisa solo si aparecen muchas preguntas que crucen proyectos.

### 3 · Modelo y motor
**¿Usamos el mejor modelo posible en el servidor 1?** `qwen3:1.7b` es una buena elección, pero no está demostrado que sea la mejor. En español, ninguno de su tamaño le gana con claridad. Los de 3–4B son algo mejores y más lentos.

**Velocidad medida en `hp-node-01`** (18 dic 2026; misma ficha, 3 preguntas por modelo, una vez cada una):

| Modelo ya instalado | Lee (tokens/s) | Escribe (tokens/s) | 120 tokens nuevos + 25 de respuesta (calculado) |
|---|---|---|---|
| `qwen3:0.6b` | 53 | 16–19 | ~4 s |
| **`qwen3:1.7b`** (el actual) | 23 | 9–11 | ~8 s |
| `qwen3:4b-instruct-2507` | 16 | 5 | ~12 s |
| `qwen3.5-instruct:4b` | 14 | 5–6 | ~13 s |

De los cuatro, solo `qwen3:4b-instruct-2507` negó que controla el péndulo, **aunque el límite estaba escrito**. El tamaño no arregla eso: lo arregla la puerta. Son muy pocas preguntas para elegir por calidad.

**Candidatos, en el orden en que se medirían:**

| Modelo | Español (EuroEval, rango: menos es mejor) | Por qué probarlo | Riesgo |
|---|---|---|---|
| `qwen3:1.7b` en Q4_0 | 2,76 ± 0,20 | Es el actual en otro formato | Puede no ganar nada |
| **LFM3-1.7B** (oct 2026) | Sin dato | En otro procesador leyó más rápido que los de 2–3B | A veces razona aunque se le apague, y eso demora |
| **Qwen3-4B-Instruct-2507** | Sin rango; lee textos igual que el de 1.7B | Ya está instalado y fue el único que negó bien | ~1,6 veces más lento |
| Gemma 4 E2B | 2,43 ± 0,25 | El mejor rango de los que caben | 3,35 GB; velocidad sin medir aquí |
| Granite 4.2 3B | Sin dato | Ganó una prueba independiente en CPU (9 de 11) | Lento |

- Los márgenes de EuroEval se traslapan, así que esas diferencias no son concluyentes.
- **Ninguno sabe callar por sí solo.** En una prueba en inglés, sin razonar, Qwen3-1.7B rechazó bien el 55 % de las preguntas sin respuesta y Qwen3-4B, el 64 %. El «no lo sé» lo decide la búsqueda, no el modelo.
- **Descartados:** LFM2.5-1.2B (lee mal en español: 4 % de respuestas exactas contra 39 % del actual), Ministral 3 3B (inventó en 24 % de los resúmenes de Vectara) y Qwen3.5-4B (más lento y peor lectura en español).

**El formato Q4_0 es una apuesta barata, no algo seguro.** `llama.cpp` tiene una ruta rápida para Q4_0 en procesadores con AVX y no para los Q4_K (leído en su código), pero la única medición que encontramos en procesadores parecidos no muestra una ventaja clara.

**Modelos MoE** (grandes, pero activan una parte chica por palabra): caben en la memoria, pero los que encontramos razonan antes de contestar o no declaran español. Quedan en segunda fila.

### 4 · Memoria
| Parte | Control | Variantes |
|---|---|---|
| **Hilo de la charla** | Historial completo: crece y se releen los turnos | Cortar por bloques (al llegar a 12 mensajes, dejar 4) · **cortar + datos anotados por el código** (nombre, tema, pregunta pendiente) · resumen hecho por el modelo en los silencios |
| **Personas** | Nada | **Tabla propia en SQLite** con atributos cerrados (nombre, carrera, rol, proyecto, gusto), donde lo nuevo reemplaza a lo viejo · Mem0, Letta, Graphiti y similares |
| **Extraer hechos** | — | Frases `atributo: valor` con la cita textual · GLiNER2.5, que no es un modelo de lenguaje |

- **Compactar pierde información.** En LongMemEval, el historial completo logró 0,77 y el resumen de un modelo de 2B, 0,43. Sirve cuando no cabe, no como primera opción.
- **Los sistemas de memoria de moda no convienen con un modelo chico:** hacen varias llamadas al modelo por recuerdo. En una comparación independiente, Mem0 logró 45,8 % y Graphiti 52,1 %; buscar en los turnos originales, 60,7 %.
- **Contra recuerdos falsos:** solo se guarda lo que la persona dice de sí misma, con su cita, su permiso y una confirmación en voz alta. «El jefe dijo que…» nunca se guarda. Los proyectos salen solo de las fichas.
- **Visitantes:** solo en memoria temporal, y se borra al terminar ([ADR-0008](decisiones/0008-identidad-y-privacidad.md)).

### 5 · Revisión antes de hablar
| Variante | Cuándo |
|---|---|
| **Comparar números y nombres con la ficha** | En vivo, milisegundos |
| Modelo de inferencia chico (MiniLM multilingüe) | Candidato en vivo, precisión modesta |
| LettuceDetect multilingüe | Fuera de línea, para el examen |

**Seguridad:** el modelo solo entrega texto. La cabeza no controla nada que no sea ella misma ([RNF-14](requisitos.md#rnf-14-la-cabeza-solo-se-controla-a-sí-misma)). **Hoy falta:** el servidor de mensajes del gemelo acepta a cualquiera; hay que darle usuarios y permisos por tema.

### 6 · Espera y trazas
- **Espera:** un gesto de «pensar» y una frase corta, variada. En realidad virtual, sobre 4 s empeora la experiencia y las frases naturales ayudan; no encontramos un estudio igual con un robot físico.
- **Trazas:** SQLite propio, sin el texto de visitantes: camino tomado, ficha, puntaje, tiempos y versión. Langfuse y Opik piden demasiado para este servidor. Phoenix puede correr en otro equipo para mirar los datos.

### 7 · Micrófono y ruido
En una feria, si no se entiende la pregunta, el modelo da lo mismo. En un museo, un robot guía falló 33 % de las veces en las salas más ruidosas y 5,9 % en la tranquila.

- **Micrófono cercano y externo**, no el de la cabeza, y un **botón para hablar**. No encontramos una prueba que compare botón y palabra de activación en ferias: es criterio nuestro.
- **No limpiar el ruido por software antes de transcribir:** en un estudio empeoró en las 40 combinaciones probadas, Parakeet incluido (inglés médico).
- **Parakeet v3 con ruido en español:** sin dato publicado. Hay que medirlo.
- **Preguntas sugeridas** en un cartel o en la pantalla: guían al público hacia lo que el robot sabe.

### 8 · Ajuste fino: al final
Un ajuste (LoRA) puede enseñar **estilo, brevedad y a decir «no lo sé»**. No sirve para enseñar los proyectos: los hechos nuevos se aprenden lento y aumentan las invenciones (2405.05904), y habría que reentrenar con cada cambio. Se hace solo si lo anterior no alcanza, con ~800 ejemplos y en una GPU gratuita.

## Los experimentos
Van en este orden; el número es solo el nombre. Cada uno cambia **una sola capa** y tiene su regla para decidir, escrita antes de medir. **Todavía no parte ninguno.**

| # | Experimento | Se compara | Gana si… |
|---|---|---|---|
| **E0** | El examen | — | Hay 150 preguntas con respuesta revisada |
| **E10** | Micrófono y ruido | Micrófono cercano y de la cabeza, con ruido suave y fuerte, voces reales | Se entiende bien más del 90 % de las preguntas |
| **E3** | Puerta | Reglas, y reglas + clasificador | 0 veces dice que controla otro equipo, y no bloquea preguntas válidas |
| **E4** | Búsqueda | Controles 1 y 2, A y B | La ficha correcta está entre las 3 primeras en más del 90 % |
| **E11** | Leer o redactar | Leer la ficha tal cual, y ficha + modelo | Más respuestas correctas en menos de 3 s; se anota qué parte se resuelve sin modelo |
| **E1** | Motor y formato | Q4_K_M y Q4_0, en Ollama y `llama-server` | Lee al menos 20 % más rápido con las mismas respuestas |
| **E2** | Modelo | Los cinco candidatos, con la ficha correcta a la vista | Más respuestas correctas sin inventar; si empatan, el más rápido |
| **E5** | Revisión | Con y sin comparación de datos | Menos datos inventados, sin callar de más |
| **E8** | Espera | Silencio, gesto, gesto + frase | La prefieren visitantes reales |
| **E12** | Los dos modos de feria | Servidor junto a la cabeza y sin internet, con un corte de luz; y servidor en el lab, por Tailscale con internet de celular | Conversa en los dos sin tocar la configuración, y se anota cuánto más demora por Tailscale |
| **E6** | Hilo de la charla | Cortar, cortar + datos, resumir | Responde «¿y quién lo hizo?» tras 10 turnos sin demorar más |
| **E7** | Personas | Tabla propia, escrita a mano y por el modelo | Una corrección reemplaza el dato viejo siempre |
| **E9** | Ajuste fino | El mejor modelo con y sin LoRA | Solo si E3 y E5 dejan fallas |

E6 y E7 bajaron de lugar: en un centro comercial, las charlas con un robot duraron menos de un minuto. La memoria larga sirve en el lab, no en la feria.

**El examen (E0):** 50 preguntas con respuesta, 35 sin respuesta, 25 de seguridad y capacidades, 20 de seguimiento y 20 con errores reales del micrófono. Se escriben sin mirar las fichas, y un 30 % se guarda sin usar hasta el final. Nuestras 14 preguntas no bastan: con 2 de 14 aciertos, el valor real puede estar entre 4 % y 40 %.

## Tres armados para comparar al final
| | Mínimo | **Recomendado** | Si un día está la GPU |
|---|---|---|---|
| Puerta | Reglas | Reglas + clasificador | Igual |
| Búsqueda | A | **B** | B, y C si hace falta |
| Respuesta | Escrita o leída de la ficha, sin modelo | Igual, con el modelo de respaldo | Igual |
| Modelo | Ninguno | El ganador de E2 en el Xeon | Granite 4.2 3B, Gemma 4 o Qwen3-4B |
| Memoria | Cortar | Cortar + datos + tabla de personas | Igual, con resumen |
| Revisión | Números y nombres | Igual | Suma el modelo de inferencia |

**El mínimo es un robot sin modelo de lenguaje**, y es el rival a vencer: si el modelo no mejora el examen, no se usa.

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
- **La GPU, con un desvío automático:** un proxy (Caddy, que ya usamos) manda el pedido a la GPU si responde y al servidor 1 si no. En la feria va apagado.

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
El modelo, los mensajes y el gemelo **escuchan solo en la dirección de Tailscale** (revisado en la configuración del servidor). Sin internet, al encender, podrían no encontrarse entre ellos (**no verificado**: se prueba en E12). Además, los mensajes del robot viven dentro del gemelo y una imagen usa la versión `latest`. Hay que separar los mensajes, usar direcciones locales y fijar versiones ([RNF-15](requisitos.md#rnf-15-conversa-sin-internet)).

## Qué no se compra todavía
Las 8 ranuras de memoria ya están ocupadas, así que agregar módulos no es una opción. Un Xeon v2 (6 núcleos) ayudaría a leer, pero sigue sin AVX2 y no todas las placas Z420 lo aceptan (dicho en foros de HP, **no verificado**). Primero, E1.

## Qué falta verificar
- Todos los tiempos «estimados» de esta página: nadie ha medido estas piezas en un Xeon sin AVX2.
- El español de LFM3 y Granite 4.2, y la fidelidad a la ficha en español de todos: no hay datos publicados.
- La medición de velocidad es de 3 preguntas por modelo, sin otras tareas corriendo a la vez.
- Varios papers son de 2026 y no tienen revisión de pares confirmada.

## Fuentes
| Tema | Fuentes |
|---|---|
| Contexto fijo contra búsqueda | WiCER, [2605.07068](https://arxiv.org/abs/2605.07068) |
| Preguntas por ficha, y búsqueda en español | [2405.12363](https://arxiv.org/abs/2405.12363) · MessIRve, [2409.05994](https://arxiv.org/abs/2409.05994) |
| Grafos | GraphRAG-Bench, [2506.05690](https://arxiv.org/abs/2506.05690) |
| Modelos de búsqueda | [bekko-a25m](https://huggingface.co/hotchpotch/bekko-embedding-v1-a25m) (MIT) · [granite-embedding-97m](https://huggingface.co/ibm-granite/granite-embedding-97m-multilingual-r2) (Apache 2.0) · [hs-rerank-1](https://huggingface.co/hindsight-ai/hs-rerank-1) (MIT) · [mLateOn](https://huggingface.co/lightonai/mLateOn) (Apache 2.0) · [XProvence](https://huggingface.co/naver/xprovence-reranker-bgem3-v2) (CC BY-NC-ND) |
| Puerta | [potion-multilingual-128M](https://huggingface.co/minishlab/potion-multilingual-128M) (MIT) · [2410.01627](https://arxiv.org/abs/2410.01627) |
| Modelos de lenguaje | [EuroEval en español](https://euroeval.com/leaderboards/Monolingual/spanish/) · rechazo correcto, [2606.00683](https://arxiv.org/abs/2606.00683) · [tabla de invenciones de Vectara](https://github.com/vectara/hallucination-leaderboard) · [LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B) · [Qwen3-4B-Instruct-2507](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) · [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B-it-qat-q4_0-gguf) · [Granite 4.2 3B](https://huggingface.co/ibm-granite/granite-4.2-3b) · [prueba independiente en CPU](https://www.secondtalent.com/resources/lfm3-1-7b-review/) |
| Motor | [`sgemm.cpp` de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/ggml/src/ggml-cpu/llamafile/sgemm.cpp) · [OpenVINO 2026.4.0](https://github.com/openvinotoolkit/openvino/releases/tag/2026.4.0) · [sqlite-vec, issue 302](https://github.com/asg017/sqlite-vec/issues/302) |
| Robots con público | Centro comercial, [2503.06241](https://arxiv.org/abs/2503.06241) · museo marítimo, [2507.12273](https://arxiv.org/abs/2507.12273) · museo alemán, [2506.22466](https://arxiv.org/abs/2506.22466) |
| Ruido | Limpiar empeora, [2512.17562](https://arxiv.org/abs/2512.17562) · [Parakeet v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) |
| Dos servidores | [swarmkit](https://github.com/moby/swarmkit) · [quórum en Swarm](https://docs.docker.com/engine/swarm/admin_guide/) · [RPC de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/rpc/README.md) · [proxy de Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy) |
| Procesadores parecidos | [llama.cpp en equipos antiguos](https://www.mgroeber.de/benchmarking-llamacpp-on-legacy-hardware-2.html) |
| Memoria | [Narva](https://github.com/Hagraeso/narva-memory-bench) · SumOne, [2611.06445](https://arxiv.org/abs/2611.06445) · [2603.02473](https://arxiv.org/abs/2603.02473) · envenenamiento, [2606.04329](https://arxiv.org/abs/2606.04329) · robot Kim, [2607.24190](https://arxiv.org/abs/2607.24190) |
| Revisión y seguridad | [LettuceDetect](https://huggingface.co/KRLabsOrg/lettucedect-v2-mmbert-base) · [OWASP LLM Top 10 2026](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10) |
| Espera | [2507.22352](https://arxiv.org/abs/2507.22352) · [2610.23336](https://arxiv.org/abs/2610.23336) |
| Ajuste fino | [2405.05904](https://arxiv.org/abs/2405.05904) · RAFT, [2403.10131](https://arxiv.org/abs/2403.10131) |

Relacionado: [qué sabe el robot y qué recuerda](estado-del-arte/conocimiento-y-memoria.md) (conceptos y glosario) · [ADR-0007](decisiones/0007-voz-y-conversacion.md) · [etapas](etapas.md) · Up: [documentación](README.md)
