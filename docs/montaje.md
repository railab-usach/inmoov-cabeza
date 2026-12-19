---
title: "Cómo se monta la inteligencia del robot"
date: 2026-12-18
tags: [plan, arquitectura, ia, voz, despliegue]
nivel: publico
---
# Cómo se monta la inteligencia del robot

**En una frase:** al simulador que ya conversa se le agregan dos piezas, un **libro de respuestas** y una **voz con audios grabados**, y el modelo de lenguaje queda como ayuda opcional. **El paso 1 ya corre en el servidor con fichas de maqueta y cumple la meta de tiempo; faltan las fichas verdaderas y probarlo con personas.** Qué sabe y qué contesta está en el [plan de IA](plan-de-ia.md); cómo se decide, en el [plan de pruebas](plan-de-pruebas.md).

## El recorrido de una pregunta
```mermaid
flowchart LR
  M["Micrófono"] --> T["Entender<br/>la voz"]
  T --> L["Libro de<br/>respuestas"]:::nuevo
  L -- "hay ficha, o «no lo sé»" --> V["Voz con<br/>audios grabados"]:::nuevo
  L -- "solo si hace falta" --> O["Modelo de<br/>lenguaje"]
  O --> R["Revisión"]
  R --> V
  V --> P["Parlante"]
  classDef nuevo fill:#d5f5e3,stroke:#1e8449,color:#000
```
Verde: lo nuevo. Lo demás ya funciona en el [simulador](decisiones/0013-simulador-en-el-navegador.md).

## El orden para construirlo
Primero un robot mínimo que funcione de punta a punta **sin modelo**. Cada paso se usa antes de empezar el siguiente.

| Paso | Qué se arma | Está listo cuando… |
|---|---|---|
| **0 · Papel** | Juntar preguntas reales ([X1](plan-de-pruebas.md)) | Se sabe cuántas tienen respuesta escrita |
| **1 · Robot mínimo** | 10 fichas, búsqueda por palabras, audios grabados, «no lo sé» y registro de cada turno | 20 turnos cumplen la [meta de tiempo](requisitos.md#rnf-05-responde-rápido), 20 preguntas se prueban solas en cada cambio y se vuelve a la versión anterior en menos de 1 minuto |
| **2 · Contenido** | Todas las fichas y un formulario para proponerlas | 0 de 60 preguntas trampa mal respondidas, y alguien que no programa logró agregar una ficha |
| **3 · Uso en el lab** | 90 minutos a la semana: leer 20 turnos, contar fallas, arreglar la más frecuente | Dos semanas sin un tipo de falla nuevo |
| **4 · Modelo y búsqueda por significado** | Se agregan de a uno | Cada uno mejora el examen; si no, no entra |
| **5 · Ensayo de feria** | Arranque sin internet y con cosas caídas | Tres arranques seguidos sin tocar nada |

### Cómo va el paso 1
Con fichas de maqueta, al 18 dic 2026:

| Qué | Cómo está |
|---|---|
| Fichas, búsqueda por palabras, «no lo sé» y límites | Escrito. El examen corre solo en cada cambio |
| Pedidos de control rechazados | 84 de 84 |
| Preguntas sin ficha en que se calla | 55 de 55 |
| Preguntas con ficha que encuentra | 27 de 29 |
| Audios grabados y registro de turnos | Andando en el servidor |
| Volver a la versión anterior | Con pruebas automáticas; falta hacerlo en el servidor |
| 20 turnos dentro de la [meta de tiempo](requisitos.md#rnf-05-responde-rápido) | Mediana 1,35 s y 90 % bajo 1,5 s, con voz de computador ([detalle](memoria-y-modelos.md)) |

**Ojo con esos números:** las preguntas las inventamos nosotros y con ellas se ajustaron las reglas. Con 15 preguntas nuevas que sí tenían ficha encontró 8; en las otras dijo «no lo sé». Los números que valen saldrán de las misiones [M-06](misiones/M-06-preguntas-reales.md) y [M-07](misiones/M-07-hazlo-caer.md).

## Las piezas
| Pieza | Qué hace | Con qué |
|---|---|---|
| Entender la voz | Voz a texto y fin de turno | Pipecat, Silero, Smart Turn y Parakeet (ya están) |
| **Libro de respuestas** | Elige ficha, pregunta de vuelta, «no lo sé» o modelo | Una función propia de Python, sin red |
| Modelo | Charla que el libro no cubre | Ollama hoy; `llama-server` si X5 muestra que ahorra tiempo |
| Revisión | Números y nombres tienen que estar en la ficha | `LimpiarRespuesta`, ampliada |
| **Voz** | Audio grabado si existe; si no, Piper | Piper (ya está) más una carpeta de audios |
| Registro | Una fila por turno | SQLite |

**La función del libro no conoce a Pipecat:** recibe un texto y devuelve una decisión. Así el examen prueba exactamente lo mismo que usa el robot, en segundos y sin micrófono.

### Ya lo probamos en chico
El 18 dic 2026 armamos una prueba desechable con Pipecat 1.19, una voz falsa y una ficha de tres oraciones:

| Caso | Resultado |
|---|---|
| Hay ficha | La dice completa y **no llama al modelo** |
| La persona interrumpe en la segunda oración | En el historial queda solo la primera: lo que alcanzó a terminar |
| No hay ficha | La pregunta pasa al modelo |
| Con el filtro de entonces | **Fallaba:** decía la ficha y después «no sé qué responder». Ya se corrigió |

Falta probarlo con la voz, el micrófono y el servidor reales.

## Las fichas viven en el repo
```mermaid
flowchart LR
  A["Alguien propone<br/>una ficha"] --> B["Otra persona<br/>la revisa"]
  B --> C["El examen<br/>corre solo"]
  C --> D["Se arma el libro:<br/>versión y audios"]
  D --> E["Se publica"]
  E -. "si algo sale mal" .-> F["Vuelve la<br/>versión anterior"]
```
- **Un archivo por ficha,** en `contenido/fichas/<proyecto>/`. El formato se revisa solo.
- **Cada libro publicado es una carpeta nueva** que no se edita. Publicar es apuntar a la nueva; volver atrás, a la anterior.
- **Quien no programa** usa un formulario de GitHub. Es público: nada de frases de visitantes.
- **Las frases que junta el equipo van en [`evaluacion/recolectadas/`](../evaluacion/recolectadas/README.md).** Vale el primer resultado, antes de ajustar nada con ellas.

## Dónde corre cada cosa
**Docker Compose en cada servidor.** Es lo que ya usamos y basta.

| Opción | Por qué no ahora |
|---|---|
| Docker Swarm | Sigue vivo, pero con dos servidores no da respaldo real: necesita tres administradores para aguantar la caída de uno |
| k3s | Lo mismo, y es más difícil de aprender |
| Servicios de Linux a mano (systemd) | Obliga a rehacer lo que ya funciona |

- **Servidor 1:** voz, libro, modelo, página y mensajes.
- **Servidor 2:** gemelo 3D, pruebas, respaldos y una **copia apagada** de todo lo del servidor 1. Si el 1 falla, se enciende a mano.

### Para que arranque sin internet
| Hoy | Cambio |
|---|---|
| Varios servicios escuchan solo en la dirección de Tailscale; si no existe al encender, Docker puede dejarlos apagados (**no verificado**, es X7) | Lo interno escucha en el propio equipo; solo los mensajes salen a la red |
| El visor usa la versión `latest` | Versión fija, con las imágenes guardadas en disco |
| La página de salud dice «ok» aunque el modelo esté caído | Informa cada pieza, y está lista después de cargar el modelo |
| Cualquiera puede mandar mensajes | Un usuario por programa y permisos por tema |
| El navegador exige conexión segura para usar el micrófono | En la feria se abre en el mismo servidor, donde no hace falta certificado |

**Cuidado:** los puertos que publica Docker se saltan el firewall `ufw`. Nunca se publica un puerto en todas las direcciones.

### Que el modelo no ahogue a la voz
Con 4 núcleos se da prioridad, no núcleos fijos: voz primero, después la cabeza, y al final el modelo y el gemelo. El modelo usa 3 hilos y tiene un tope de tiempo: si no responde, el robot dice «no lo sé».

## Si algo se cae
| Se cae | El robot… |
|---|---|
| El modelo | Responde solo con el libro |
| La búsqueda por significado | Busca por palabras |
| La voz sintética | Usa solo los audios grabados |
| Los mensajes a la cara | Conversa sin moverla |
| Un libro nuevo con errores | Sigue con el anterior |

Además hay un interruptor **«solo libro»**. Proponemos partir las ferias así. El operador puede activarlo sin pedir permiso, y nadie edita fichas durante la feria.

## Qué se registra
| | En feria | En pruebas internas, con consentimiento firmado |
|---|---|---|
| Ficha elegida, puntajes, tiempos, versiones, errores | Sí | Sí |
| Marca del operador: oyó mal, ficha equivocada, falta ficha | Sí | Sí |
| Lo que dijo la persona | **Nunca** | Texto por 30 días, sin audio |

Esto tiene un costo: en feria se pierde cómo pregunta la gente de verdad. Por eso el operador anota el **tema** («preguntan por el costo») y el equipo lo reproduce después en el lab. El registro automático de Pipecat guarda los textos, así que no se usa con visitantes.

## Qué no construir
Agentes, LangChain, llamadas a funciones, ramas paralelas, base de datos vectorial, panel de registros, editor web de fichas, cambio automático de servidor ni interrumpir al robot con la voz (hasta resolver el eco). Anthropic recomienda partir por la solución más simple y agregar complejidad solo cuando haga falta.

## Detalle técnico
- **Dónde entra el libro:** un `FrameProcessor` entre `agregadores.user()` y el LLM. Recibe el `LLMContextFrame`; si hay ficha, emite `LLMFullResponseStartFrame`, un `AggregatedTextFrame` por oración y `LLMFullResponseEndFrame`.
- **Choques con `bot.py`, ya corregidos:** `LimpiarRespuesta` cuenta los `AggregatedTextFrame`, y `Estados` junta el texto al salir del parlante. Si contara al salir de la voz, con audios grabados mostraría la ficha completa aunque la corten.
- **Ruidos sin palabras:** si un ruido interrumpe al robot, Pipecat 1.19 llama al modelo con una instrucción en inglés. Se cambió por «¿Me lo repites?» (`empty_user_turn`).
- **Contexto del modelo:** los turnos que contestó el libro se acumulan sin que el modelo los lea. Se le pasa uno corto: ficha, último turno y pregunta.
- **Audios:** la clave combina texto, voz, versión y ajustes. Si algo cambia, se graba de nuevo.
- **Motor:** la versión actual de Ollama usa `llama-server` por dentro, así que no esperamos más velocidad. La ventaja sería controlar la plantilla para no releer la respuesta anterior (**no verificado**). La imagen oficial trae una variante para procesadores con AVX sin AVX2.
- **Reinicio:** `restart: always`, y cada programa reintenta sus conexiones; al encender el equipo, Docker no espera a que el servicio del que depende esté sano.

## Por resolver
- El [ADR-0008](decisiones/0008-identidad-y-privacidad.md) borra las conversaciones al final del día, y aquí proponemos no guardar el texto de visitantes.
- El [RF-10](requisitos.md) dice que el modelo elige la emoción; aquí viene en la ficha.
- El servidor del lab tiene una decisión anterior (systemd) que hay que actualizar a Compose.

## Palabras
- **Docker Compose:** un archivo que dice qué programas correr y cómo, para encenderlos todos juntos.
- **Ficha:** una pregunta típica con su respuesta revisada.
- **Examen:** preguntas con respuesta conocida que se prueban solas en cada cambio.

## Fuentes
[Partir simple, Anthropic](https://www.anthropic.com/engineering/building-effective-agents) · [evaluar desde fallas reales, Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) · [preguntas frecuentes sobre evaluación, Hamel Husain](https://hamel.dev/blog/posts/evals-faq/) · [plataforma de IA por partes, Chip Huyen](https://huyenchip.com/2024/07/25/genai-platform.html) · [lecciones de un año con modelos](https://applied-llms.org/) · [12-factor agents](https://github.com/humanlayer/12-factor-agents) · [reglas de aprendizaje automático, Google](https://developers.google.com/machine-learning/guides/rules-of-ml) · [código de Pipecat 1.19](https://github.com/pipecat-ai/pipecat/tree/v1.19.0/src/pipecat) · [`llama-server`](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) · [reinicio en Docker](https://docs.docker.com/engine/containers/start-containers-automatically/) · [Docker y el firewall](https://docs.docker.com/engine/network/packet-filtering-firewalls/) · [administradores en Swarm](https://docs.docker.com/engine/swarm/admin_guide/)

Relacionado: [plan de IA](plan-de-ia.md) · [plan de pruebas](plan-de-pruebas.md) · [ADR-0014](decisiones/0014-conversacion-local.md) · Up: [documentación](README.md)
