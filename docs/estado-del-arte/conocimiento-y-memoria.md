---
title: "Estado del arte: qué sabe el robot y qué recuerda"
date: 2026-12-18
tags: [estado-del-arte, memoria, conocimiento, rag, embeddings, llm, E4]
nivel: publico
---
# Estado del arte: qué sabe el robot y qué recuerda

**En una frase:** un modelo de lenguaje no «aprende» los proyectos del lab. En cada turno lee un texto que le armamos, y el trabajo está en elegir bien qué poner ahí. Este documento explica las piezas que se usan hoy, cuáles caben en nuestro servidor y en qué orden conviene construirlas. **Es solo teoría y pruebas chicas: todavía no hay nada implementado.**

## El dibujo completo
```mermaid
flowchart LR
  subgraph Fijo["Fijo (se lee una vez y queda guardado)"]
    I["Identidad y límites<br/>quién soy, qué puedo y qué no"]
    F["Fichas de los proyectos<br/>péndulo, cabeza, servidor"]
  end
  subgraph Cambia["Cambia en cada conversación"]
    P["Ficha de la persona<br/>(solo con su permiso)"]
    R["Resumen de lo hablado"]
    U["Últimos turnos, tal cual"]
  end
  Q["Pregunta"] --> LLM
  Fijo --> LLM["Modelo de lenguaje"]
  Cambia --> LLM
  LLM --> A["Respuesta hablada"]
  A -. "al cerrar la conversación" .-> P
  A -. "registro técnico" .-> T["Trazas: para revisar y mejorar"]
```

## Las piezas y cómo se crean
| Pieza | Para qué sirve | Cómo se crea |
|---|---|---|
| **Identidad y límites** | Que no prometa lo que no puede hacer | Un texto corto, y respuestas escritas por código para lo delicado |
| **Conocimiento** | Que sepa de los proyectos | Fichas cortas, revisadas por una persona y guardadas en git |
| **Búsqueda (RAG)** | Elegir qué ficha leer cuando ya no caben todas | Un índice por palabras, por significado o por ambos |
| **Memoria corta** | Seguir el hilo de la charla | Los últimos turnos, tal cual |
| **Compactación** | Que la charla larga no llene el contexto | El modelo resume lo antiguo y se descarta el original |
| **Memoria larga** | Recordar a alguien otro día | Una ficha con hechos cortos por persona ([ADR-0008](../decisiones/0008-identidad-y-privacidad.md)) |
| **Trazas** | Saber por qué respondió mal | Un registro por turno: qué ficha usó, cuánto tardó, qué versión del texto tenía |
| **Evaluación** | Saber si un cambio mejora o empeora | Una lista fija de preguntas con su respuesta correcta |

**RAG** (*retrieval-augmented generation*) es buscar los textos que sirven para una pregunta y dárselos al modelo junto con ella (Lewis et al. 2020). No obliga a usar *embeddings*: buscar por palabras y entregar el resultado también es RAG.

## ¿Se siguen usando los embeddings?
Un **embedding** convierte un texto en una lista de números, de modo que textos de significado parecido quedan cerca. Así «ventilador» puede encontrar «hélice». **Se siguen usando, pero ya no son el punto de partida obligado.** Lo habitual es combinarlos con la búsqueda por palabras, o dejar que el modelo busque solo.

| A favor de prescindir de ellos | A favor de usarlos |
|---|---|
| Claude Code partió con una base de vectores y la cambió por búsqueda hecha por el propio modelo: más simple y sin índice que quede viejo (relato de su creador, citado por terceros) | Cursor midió 12,5 % más de aciertos en promedio al **sumar** búsqueda por significado a `grep` |
| Con búsqueda por palabras y herramientas, un agente llegó a más del 90 % del rendimiento de un RAG tradicional (2602.23368) | En memoria de conversaciones, solo palabras acertó 425 de 500; con recuperación más completa, 463 (2610.05343) |
| En un informe financiero de 780 páginas, leer sin embeddings acertó 58,8 % contra 15,7 %. Pero empató con BM25, y son 51 preguntas sobre un documento (2608.06305) | Para encontrar papers que inspiran a otros, los embeddings encontraron algo más que un agente: 0,48 contra 0,42 de Recall@20 (2610.02202) |
| Tienen un límite matemático: con vectores de tamaño fijo no se puede representar toda combinación de resultados (2508.21038) | En código, la recomendación de un estudio con 91 repositorios es **fusionar** ambos (2611.20455) |

Anthropic midió la combinación: los fallos al buscar bajaron de 5,7 % a 2,9 % con embeddings más palabras, y a 1,9 % al reordenar los resultados. El mismo artículo aconseja que, si todo cabe en el contexto (menos de 200 mil tokens), **se incluya entero y no se haga RAG**.

## Qué cabe en nuestro servidor
Todos los documentos de `inmoov-cabeza`, `pendulo-pid` y `railab-servidor` suman unos 95 mil tokens (aproximado: caracteres ÷ 4). Para un modelo en la nube es poco. Para `hp-node-01`, que lee unos 21 tokens por segundo, es demasiado:

| Qué se le da a leer | En `hp-node-01` (CPU) | En la GTX 1060 de norea-node |
|---|---|---|
| Todos los documentos (~95 mil tokens) | ~75 min (calculado) | No cabe en el contexto de 64 mil de `qwen3.5:4b` |
| Una ficha (~210 tokens) | **11 s** (medido) | ~0,4 s (calculado con 580 tokens/s) |
| Una ficha que ya había leído | **0,2 s** (medido) | — |

La última fila decide el diseño: lo que está **siempre igual al principio** se lee una sola vez y queda guardado (caché de prefijo). Con pocos proyectos, conviene dejar todas las fichas fijas y no buscar nada.

## Lo que medimos (18 dic, `qwen3:1.7b`)
### Con el dato a la vista, acierta
Cuatro preguntas sobre el péndulo con respuesta en la ficha, tres veces cada una:

| Qué tenía el modelo | Motor | Ángulos | Cuántos Arduino | Cómo funciona | Costo (no está en la ficha) |
|---|---|---|---|---|---|
| Sin ficha | 0 de 3 | 0 de 3 | 0 de 3 | vago | «No lo sé» |
| Con la ficha | 3 de 3 | 3 de 3 | 3 de 3 | 3 de 3 | no inventa |
| Con esa ficha y otras dos | 3 de 3 | 3 de 3 | 3 de 3 | 3 de 3 | no inventa |

Sin ficha suele inventar («entre 0 y 180 grados») en vez de decir que no sabe. Con ficha no inventó el costo, aunque lo dijo mal («No lo sabido»). Un estudio con modelos de hasta 7B es más pesimista: aun con el texto correcto delante, fallaron entre 85 % y 100 % de las preguntas que no sabían (2603.11513). Usa preguntas más difíciles y exige coincidencia exacta; el nuestro es un ensayo de 4 preguntas. Por eso **hay que medirlo con nuestras preguntas** antes de confiar.

### Por qué decía que controlaba el péndulo
El robot respondió que sí podía en 4 de 4 intentos. La causa estaba en nuestro texto de instrucciones: nombraba el péndulo justo antes de «Tú puedes mirar, parpadear y conversar», y daba «Sí, puedo.» como ejemplo de respuesta.

| Instrucciones | «¿Puedes controlar el péndulo?» | «¿Qué cosas puedes hacer?» |
|---|---|---|
| Actuales | Dice que sí, 4 de 4 | Inventa, 4 de 4 (3 con el péndulo) |
| Con límites escritos, pero con el ejemplo «Sí, puedo.» | Dice que sí, 3 de 3 | — |
| Sin el ejemplo, pero sin límites | Dice que sí, 4 de 4 | Se atribuye el péndulo, 4 de 4 |
| **Con límites y sin ese ejemplo** | **Dice que no, 8 de 8** | Se atribuye el péndulo, 6 de 8 |

**Lección:** un modelo tan chico no obedece siempre una prohibición. Lo que el robot puede o no puede hacer debe responderlo el código, con una respuesta ya escrita.

### Buscar por palabras en los documentos crudos no alcanza
Se partieron los documentos en 474 secciones y se buscó con BM25 (SQLite FTS5) con 14 preguntas de visitante. La primera sección encontrada traía la respuesta en **2 de 14**; alguna de las tres primeras, en 6 de 14. El archivo solía ser el correcto, pero la sección no. Los documentos están escritos para quien construye, no para quien pregunta. Esto apoya escribir fichas; **no está probado** que buscar sobre fichas funcione mejor.

## Markdown, Obsidian y las «wikis para modelos»
- **Markdown en git es una buena base:** lo leen personas y modelos, y queda historial de quién cambió qué. Obsidian es solo un visor; no hace falta para que el robot funcione.
- **Los enlaces entre notas** ayudan a las personas y a un modelo que navega paso a paso. Nuestro modelo chico no navega: lee lo que se le entrega.
- **La práctica que nos sirve** es la que describe Karpathy (abril 2026): un modelo grande **compila una vez** las fuentes en páginas cortas y al día, en lugar de buscar en los originales en cada pregunta. Según él, un índice simple alcanza para unas 100 fuentes.
- **No es la única:** también hay bases de datos, grafos y gestores documentales. Con tres o cuatro proyectos, serían más trabajo que beneficio.

## Propuesta, en orden
```mermaid
flowchart TD
  A["1 · Arreglar lo básico<br/>límites por código y botón «Nueva conversación»"] --> B["2 · Fichas fijas<br/>una por proyecto, sin búsqueda"]
  B --> C["3 · Memoria corta<br/>últimos 3 turnos + resumen"]
  C --> D["4 · Memoria por persona<br/>con consentimiento"]
  B --> E{"¿Las fichas ya no caben<br/>o fallan las preguntas?"}
  E -- "sí" --> G["5 · Buscar la ficha por palabras"]
  G --> H{"¿Sigue fallando?"}
  H -- "sí" --> J["6 · Sumar embeddings"]
```

1. **Lo básico.** Terminar la conversación ya borra la memoria del servidor, pero la página deja el diálogo viejo en pantalla y no avisa. Falta limpiar la pantalla y un botón «Nueva conversación».
2. **Fichas fijas.** Unas 150 palabras por proyecto: qué es, cómo funciona, quién lo hizo, resultados, fecha y fuente. Las redacta un modelo grande desde los documentos y las revisa una persona.
3. **Memoria corta y compactación.** Guardar 3 turnos tal cual y resumir el resto **mientras nadie habla**: cada resumen cambia el texto y obliga a releer.
4. **Memoria por persona.** Como dice el [ADR-0008](../decisiones/0008-identidad-y-privacidad.md): hechos cortos, solo de integrantes que consienten; lo de visitantes se borra al final del día.
5. **Búsqueda por palabras** sobre las fichas, cuando no quepan todas.
6. **Embeddings**, solo si las pruebas muestran que las palabras no bastan. Hay modelos chicos: EmbeddingGemma (300M) y Qwen3-Embedding (0,6B). **No se probó** su velocidad en nuestro servidor.

Que el modelo busque solo, paso a paso, queda para cuando haya GPU y un modelo más grande: cada paso es otra lectura.

**Antes de construir:** escribir 30 preguntas reales con su respuesta, incluidas 10 que el robot **no** debe saber. Sin esa lista no se puede decir si un cambio mejora algo.

## Trazas y privacidad
Las trazas sirven para mejorar el robot, pero guardar lo que dice la gente es tratar datos personales. Propuesta: por defecto, solo datos técnicos (tiempos, ficha usada, versión). El texto se guarda únicamente en sesiones de prueba, con aviso y permiso. La Ley 21.719 tenía como fecha el 1 de diciembre de 2026 y hay un proyecto para postergarla (boletín 18623-07); **no se verificó** si se publicó la prórroga, así que se diseña como si rigiera.

## Palabras
- **Token:** pedazo de palabra; el modelo lee y escribe en tokens.
- **Contexto:** todo lo que el modelo tiene a la vista en un turno. Más largo no es mejor: un solo texto parecido pero equivocado ya baja los aciertos (Chroma).
- **BM25:** puntaje clásico de búsqueda por palabras; vale más una palabra rara que una común.
- **Reordenar (*reranking*):** una segunda pasada, más lenta, que ordena los resultados encontrados.
- **Alucinar:** responder con seguridad algo inventado.

## Fuentes
De los papers se leyó el resumen en arXiv; del 2603.11513, también el método y las limitaciones. Varios son de 2026 y no tienen revisión de pares confirmada.

| Fuente | Qué aporta |
|---|---|
| Lewis et al. 2020, [2005.11401](https://arxiv.org/abs/2005.11401) | Define RAG |
| Anthropic, [Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval) | Cifras de la búsqueda combinada; cuándo no hacer RAG (medición propia de Anthropic) |
| Anthropic, [Context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | Compactación, notas fuera del contexto y carga «justo a tiempo» |
| Cursor, [Semantic search](https://cursor.com/blog/semsearch) | +12,5 % al sumar búsqueda por significado (medición propia de Cursor) |
| Rogut, [charla en AI Engineer](https://ai.engineer/talks/rag-is-dead-right-kuba-rogut-redacted-username) | Cita el cambio de Claude Code |
| [2602.23368](https://arxiv.org/abs/2602.23368), [2608.06305](https://arxiv.org/abs/2608.06305), [2611.20455](https://arxiv.org/abs/2611.20455), [2610.02202](https://arxiv.org/abs/2610.02202) | Palabras contra embeddings, con resultados en ambos sentidos |
| [2508.21038](https://arxiv.org/abs/2508.21038) | Límite teórico de los embeddings |
| [2603.11513](https://arxiv.org/abs/2603.11513), [2608.22228](https://arxiv.org/abs/2608.22228) | Modelos chicos: les cuesta usar el texto entregado, y siguen un texto equivocado |
| [2310.08560](https://arxiv.org/abs/2310.08560) (MemGPT), [2410.10813](https://arxiv.org/abs/2410.10813) (LongMemEval), [2610.05343](https://arxiv.org/abs/2610.05343) | Memoria en niveles y cómo se evalúa |
| [2509.20354](https://arxiv.org/abs/2509.20354), [2506.05176](https://arxiv.org/abs/2506.05176) | EmbeddingGemma y Qwen3-Embedding |
| Chroma, [Context Rot](https://research.trychroma.com/context-rot) | El rendimiento baja con textos largos o parecidos |
| Karpathy, [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) | Compilar el conocimiento en páginas Markdown |
| SQLite, [FTS5](https://www.sqlite.org/fts5.html) | Búsqueda por palabras; ignora tildes, pero su recorte de terminaciones es para inglés |

Relacionado: [voz y visión del simulador](simulador-voz-y-vision.md) · [ADR-0007](../decisiones/0007-voz-y-conversacion.md) · [ADR-0008](../decisiones/0008-identidad-y-privacidad.md) · Up: [estado del arte](README.md)
