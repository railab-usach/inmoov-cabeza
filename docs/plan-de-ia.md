---
title: "Plan de la inteligencia del robot: qué sistemas montar y cómo elegirlos"
date: 2026-12-18
tags: [plan, ia, llm, rag, memoria, evaluacion, E3, E4]
nivel: publico
---
# Plan de la inteligencia del robot

**En una frase:** el modelo de lenguaje es chico y lento, así que el sistema que lo rodea tiene que hacer casi todo el trabajo: reconocer la pregunta, encontrar el dato exacto, entregarle poco texto y revisar lo que va a decir. **Esto es planificación: nada de lo que sigue está construido.**

## Cómo quedaría
```mermaid
flowchart TD
  V["Lo que dijo la persona<br/>(voz a texto)"] --> E{"1 · Puerta<br/>¿qué tipo de pregunta es?"}
  E -- "quién eres, qué puedes hacer,<br/>pregunta frecuente" --> R["Respuesta ya escrita"]
  E -- "pregunta de un proyecto" --> B["2 · Buscar<br/>palabras + significado"]
  E -- "charla" --> L
  B --> U{"¿Hay una ficha<br/>que de verdad calce?"}
  U -- "no" --> N["«Eso no lo sé todavía»"]
  U -- "sí: 1 o 2 fichas cortas" --> L["3 · Modelo de lenguaje"]
  M["4 · Memoria<br/>hilo de la charla y ficha de la persona"] --> L
  L --> C{"5 · Revisión por oración<br/>¿los números y nombres<br/>están en la ficha?"}
  C -- "sí" --> H["Voz"]
  C -- "no" --> N
  R --> H
  N --> H
  H -.-> T[("6 · Trazas")]
  T -.-> X["7 · Examen<br/>150 preguntas"]
```

Hay tres caminos y **solo uno usa el modelo**. Las respuestas escritas son las más rápidas y las únicas que no pueden inventar.

## El límite del hardware
| | `hp-node-01` (siempre encendido) | norea-node (opcional, compartido) |
|---|---|---|
| Procesador | Xeon E5-1607 de 2012: 4 núcleos, **con AVX, sin AVX2** | GTX 1060 de 6 GB |
| Memoria libre | ~13 GB | 8 GB en total |
| Leer / escribir | ~21 / 7–9 tokens por segundo (`qwen3:1.7b`, medido) | ~580 / 29 (`qwen3.5:4b`, medido) |

- **Leer es lo caro:** 200 tokens nuevos cuestan ~10 s en el Xeon. Por eso la precisión de la búsqueda vale más que la cantidad.
- **La meta de 3 s:** entender la voz ya toma 1,5–1,7 s desde que la persona calla (medido). Quedan ~1,4 s para pensar y hablar. En el Xeon eso alcanza para las respuestas escritas. Para las del modelo, probablemente no: harán falta la GPU o un gesto que haga natural la espera.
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
| Modelo | Dónde | Por qué probarlo | Riesgo |
|---|---|---|---|
| `qwen3:1.7b` | Xeon | Control | Inventa y repite |
| **LFM2.5-1.2B-Instruct** | Xeon | Más liviano; su ficha le da mejor seguimiento de instrucciones; declara español | Licencia propia: gratis bajo 10 millones de dólares de ingresos |
| **LFM3-1.7B** (oct 2026) | Xeon | Prefiere callar a inventar: 92,9 de «no alucinación» según su fabricante | A veces razona aunque se le apague, y eso demora |
| Granite 4.2 3B | Xeon y GPU | El mejor en una prueba independiente en CPU (9 de 11) | Lento en el Xeon |
| Gemma 4 E2B, `qwen3.5:4b` | GPU | Ya medidos: 49 y 29 tokens por segundo | Necesitan la GPU libre |

**La mejora más barata está en el formato.** `llama.cpp` acelera los modelos en formato **Q4_0** en procesadores con AVX, pero no los Q4_K (leído en su código). Hoy usamos un Q4_K_M. Se prueba el mismo modelo en ambos formatos, y `llama-server` contra Ollama.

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

### 7 · Ajuste fino: al final
Un ajuste (LoRA) puede enseñar **estilo, brevedad y a decir «no lo sé»**. No sirve para enseñar los proyectos: los hechos nuevos se aprenden lento y aumentan las invenciones (2405.05904), y habría que reentrenar con cada cambio. Se hace solo si lo anterior no alcanza, con ~800 ejemplos y en una GPU gratuita.

## Los experimentos, en orden
Cada uno cambia **una sola capa** y tiene su regla para decidir, escrita antes de medir.

| # | Experimento | Se compara | Gana si… |
|---|---|---|---|
| **E0** | El examen | — | Hay 150 preguntas con respuesta revisada |
| **E1** | Motor y formato | Q4_K_M y Q4_0, en Ollama y `llama-server` | Lee al menos 20 % más rápido con las mismas respuestas |
| **E2** | Modelo | Los cinco de la tabla, con la ficha correcta a la vista | Más respuestas correctas sin inventar; si empatan, el más rápido |
| **E3** | Puerta | Reglas, y reglas + clasificador | 0 veces dice que controla otro equipo, y no bloquea preguntas válidas |
| **E4** | Búsqueda | Controles 1 y 2, A y B | La ficha correcta está entre las 3 primeras en más del 90 % |
| **E5** | Revisión | Con y sin comparación de datos | Menos datos inventados, sin callar de más |
| **E6** | Hilo de la charla | Cortar, cortar + datos, resumir | Responde «¿y quién lo hizo?» tras 10 turnos sin demorar más |
| **E7** | Personas | Tabla propia, escrita a mano y por el modelo | Una corrección reemplaza el dato viejo siempre |
| **E8** | Espera | Silencio, gesto, gesto + frase | La prefieren visitantes reales |
| **E9** | Ajuste fino | El mejor modelo con y sin LoRA | Solo si E3 y E5 dejan fallas |

**El examen (E0):** 50 preguntas con respuesta, 35 sin respuesta, 25 de seguridad y capacidades, 20 de seguimiento y 20 con errores reales del micrófono. Se escriben sin mirar las fichas, y un 30 % se guarda sin usar hasta el final. Nuestras 14 preguntas no bastan: con 2 de 14 aciertos, el valor real puede estar entre 4 % y 40 %.

## Tres armados para comparar al final
| | Mínimo | **Recomendado** | Con GPU |
|---|---|---|---|
| Puerta | Reglas | Reglas + clasificador | Igual |
| Búsqueda | A | **B** | B, y C si hace falta |
| Modelo | El ganador de E2 en el Xeon | Igual | Granite 4.2 3B, Gemma 4 o `qwen3.5:4b` |
| Memoria | Cortar | Cortar + datos + tabla de personas | Igual, con resumen |
| Revisión | Números y nombres | Igual | Suma el modelo de inferencia |

Con la GPU se cambia solo la dirección del modelo (`LLM_BASE_URL`); si no está libre, se vuelve al Xeon.

## Qué no se compra todavía
Las 8 ranuras de memoria ya están ocupadas, así que agregar módulos no es una opción. Un Xeon v2 (6 núcleos) ayudaría a leer, pero sigue sin AVX2 y no todas las placas Z420 lo aceptan (dicho en foros de HP, **no verificado**). Primero, E1.

## Qué falta verificar
- Todos los tiempos «estimados» de esta página: nadie ha medido estas piezas en un Xeon sin AVX2.
- El español de los modelos: las cifras son de sus fabricantes y casi todas en inglés.
- Varios papers son de 2026 y no tienen revisión de pares confirmada.

## Fuentes
| Tema | Fuentes |
|---|---|
| Contexto fijo contra búsqueda | WiCER, [2605.07068](https://arxiv.org/abs/2605.07068) |
| Preguntas por ficha, y búsqueda en español | [2405.12363](https://arxiv.org/abs/2405.12363) · MessIRve, [2409.05994](https://arxiv.org/abs/2409.05994) |
| Grafos | GraphRAG-Bench, [2506.05690](https://arxiv.org/abs/2506.05690) |
| Modelos de búsqueda | [bekko-a25m](https://huggingface.co/hotchpotch/bekko-embedding-v1-a25m) (MIT) · [granite-embedding-97m](https://huggingface.co/ibm-granite/granite-embedding-97m-multilingual-r2) (Apache 2.0) · [hs-rerank-1](https://huggingface.co/hindsight-ai/hs-rerank-1) (MIT) · [mLateOn](https://huggingface.co/lightonai/mLateOn) (Apache 2.0) · [XProvence](https://huggingface.co/naver/xprovence-reranker-bgem3-v2) (CC BY-NC-ND) |
| Puerta | [potion-multilingual-128M](https://huggingface.co/minishlab/potion-multilingual-128M) (MIT) · [2410.01627](https://arxiv.org/abs/2410.01627) |
| Modelos de lenguaje | [LFM2.5-1.2B](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct) · [LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B) · [Granite 4.2 3B](https://huggingface.co/ibm-granite/granite-4.2-3b) · [prueba independiente en CPU](https://www.secondtalent.com/resources/lfm3-1-7b-review/) |
| Motor | [`sgemm.cpp` de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/ggml/src/ggml-cpu/llamafile/sgemm.cpp) · [OpenVINO 2026.4.0](https://github.com/openvinotoolkit/openvino/releases/tag/2026.4.0) · [sqlite-vec, issue 302](https://github.com/asg017/sqlite-vec/issues/302) |
| Memoria | [Narva](https://github.com/Hagraeso/narva-memory-bench) · SumOne, [2611.06445](https://arxiv.org/abs/2611.06445) · [2603.02473](https://arxiv.org/abs/2603.02473) · envenenamiento, [2606.04329](https://arxiv.org/abs/2606.04329) · robot Kim, [2607.24190](https://arxiv.org/abs/2607.24190) |
| Revisión y seguridad | [LettuceDetect](https://huggingface.co/KRLabsOrg/lettucedect-v2-mmbert-base) · [OWASP LLM Top 10 2026](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10) |
| Espera | [2507.22352](https://arxiv.org/abs/2507.22352) · [2610.23336](https://arxiv.org/abs/2610.23336) |
| Ajuste fino | [2405.05904](https://arxiv.org/abs/2405.05904) · RAFT, [2403.10131](https://arxiv.org/abs/2403.10131) |

Relacionado: [qué sabe el robot y qué recuerda](estado-del-arte/conocimiento-y-memoria.md) (conceptos y glosario) · [ADR-0007](decisiones/0007-voz-y-conversacion.md) · [etapas](etapas.md) · Up: [documentación](README.md)
