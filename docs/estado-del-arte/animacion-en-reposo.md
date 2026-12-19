---
title: "Estado del arte: animación en reposo (E1-4)"
date: 2026-12-18
tags: [estado-del-arte, animacion, parpadeo, E1-4]
nivel: publico
---
# Estado del arte: que la cabeza parezca viva cuando nadie le habla

**En una frase:** una cara quieta parece muerta. Las personas parpadean unas 17 veces por minuto, los ojos nunca están del todo fijos y el cuerpo se mueve un poco al respirar. Los robots sociales actuales copian eso con **capas** que se suman, y aquí se revisa qué cabe en nuestro hardware (Pi 3B, Arduino Uno + PCA9685, servos MG90S). Es la base del reto E1-4 y del requisito [RF-03](../requisitos.md#rf-03-parecer-vivo-en-reposo).

## Cómo se arma (el diagrama primero)
```mermaid
flowchart LR
  subgraph Capas["Capas (de abajo hacia arriba)"]
    E["0 · Expresión<br/>(pose base, E1-5)"]
    R["10 · Respiración<br/>+ deriva del cuello"]
    M["20 · Sacadas de fijación<br/>(ojos)"]
    P["90 · Parpadeo<br/>(manda en los párpados)"]
  end
  E --> X(("Mezclador<br/>50 Hz"))
  R -->|suma| X
  M -->|suma| X
  P -->|reemplaza| X
  X --> L["Límites de servos.yaml<br/>y velocidad máxima"]
  L --> S{"SALIDA_SERVOS"}
  S -->|gemelo| G["MQTT inmoov/servos/pose<br/>→ gemelo 3D"]
  S -->|serial| U["Uno → PCA9685 → servos"]
```

Dos formas de mezclar, como en los sistemas reales:
- **Suma (aditiva):** la respiración y los movimientos de ojos se suman como un desvío chico sobre la expresión que haya.
- **Reemplazo (override por canal):** el parpadeo es absoluto: mientras dura, manda en los párpados aunque la expresión pida otra cosa, y al terminar devuelve el control.

```mermaid
gantt
  title Un parpadeo (Kwon et al. 2013)
  dateFormat x
  axisFormat %L ms
  Cierre (rápido)          :0, 110
  Cerrado                  :110, 170
  Apertura hasta el 97 %   :170, 330
```

## Qué se hace hoy → qué cabe en nuestro hardware
Números base: un MG90S gira **600 °/s** sin carga a 4,8 V (0,10 s/60°, [ficha de TowerPro](https://www.towerpro.com.tw/product/mg90s-3/)). El PCA9685 divide los 20 ms del ciclo en 4096 cuentas (4,88 µs cada una); si 1000–2000 µs son ~180°, cada cuenta vale **~0,9°** (supuesto, **no verificado** para nuestros MG90S).

| Lo que se hace hoy | ¿Cabe en Pi 3B + Uno/PCA9685 + MG90S? | Por qué |
|---|---|---|
| Parpadeo asimétrico: cierra en ~110 ms y abre más lento, y se ve más natural si cierra del todo (Kwon 2013, Trutoiu 2011) | **Sí**, si el párpado recorre ≤ 60° | 60° a 600 °/s = 100 ms. Con 90° ya tarda 150 ms. Falta medir el recorrido real del párpado de la i2Head |
| Intervalos irregulares entre parpadeos, ~17/min en reposo (Bentivoglio 1997) | **Sí** | Un número al azar por parpadeo: costo nulo |
| Microsacadas de < 1° (Martinez-Conde 2004) | **No** | Equivalen a ≤ 1 cuenta del PCA9685; la banda muerta y el juego de engranes las tapan |
| Sacadas de fijación de 2–5° cada ~1 s (estilo «Eyes alive», Lee 2002) | **Sí** (es lo que usamos) | 5° a 600 °/s = 8 ms, menos que una trama de 20 ms: llega en un paso |
| Respiración que mueve la cabeza unos 0,5° | **No así**: se usa ≥ 2° | 0,5° es menos de una cuenta y el servo zumba; 2–3° son 2–3 cuentas |
| Ruido suave (Perlin, Ornstein-Uhlenbeck) en 8–10 canales a 50 Hz | **Sí** | Una suma y una multiplicación por canal y paso. Medido: ~1 % de un núcleo en un Mac (en la Pi: **no verificado**) |
| Mirada que sigue caras con capas de atención (Disney, Pan 2020) | **Después** (E2) | Aún no hay cámara en uso |
| Animaciones grabadas por canal, que dejan seguir lo demás (Ameca/Tritium) | **Sí, en pequeño** | Es lo que hace la capa «Expresión» (E1-5) |

## Lo que hacen otros
- **Disney Research (Pan et al. 2020):** apila conductas simples (sacadas, parpadeo, respiración) y deja que una capa superior las «subsuma» cuando aparece algo interesante. Cada actuador tiene su propio ancho de banda.
- **Engineered Arts (Ameca, software Tritium):** cada animación declara qué partes controla; el resto sigue con su movimiento. Es un *override* por canal (documentación pública en parte; el detalle del arbitraje: **no verificado**).
- **BML y SmartBody** (agentes virtuales): reparten la conducta por canal (mirada, cabeza, cara) con prioridades y puntos de sincronización.
- **InMoov / MyRobotLab** (Apache-2.0, rama `develop` revisada el 18 dic): `InMoov2Head.blink()` fija una sola velocidad al azar (40–150) para cerrar y abrir, sin la asimetría humana, y después llama a `moveToBlocking(180, 180)` y `(0, 0)`, que en esa clase mueven el **cuello y el giro**, no los párpados. `autoBlink()` está vacío. `InMoov2` usa el servicio `Random` para llamar a `moveHead` cada 200–1000 ms con ángulos uniformes (70–110°, 65–115°, 70–110°), sin capas ni prioridades. Este reto mejora eso.
- **Evidencia de que vale la pena:** agregar respiración como acción secundaria mejoró casi todas las medidas de percepción de un robot (Terzioglu 2020), y un parpadeo mal diseñado puede *bajar* la simpatía (Iimori et al. 2023). Por eso RF-03.2 se valida con personas.

## Las cifras que usa el código
| Parámetro | Valor | De dónde sale |
|---|---|---|
| Parpadeos por minuto | ~15 (en 60 s: 10–20 el 99,8 % de las veces) | Reposo humano 17/min (Bentivoglio 1997), IC 95 % de 8 a 21 (Doughty 2001); ajustado para cumplir RF-03.1 |
| Intervalo entre parpadeos | log-normal, mediana 3,9 s, σ = 0,4, mínimo 0,8 s | **Decisión de diseño**: la log-normal de Bentivoglio describe tasas entre personas, no intervalos. Un σ humano más alto sacaría corridas de 60 s fuera de 10–20 |
| Parpadeo doble | 5 % | Diseño (**no verificado** en fuente) |
| Forma del parpadeo | cierre 110 ms, cerrado 60 ms, apertura 160 ms (97 % abierto a los ~300 ms) | Kwon 2013, texto completo: cierra en ~110 ms, 58 ± 4 ms cerrado, 97 % abierto a los 299 ± 8 ms; la cola lenta final (273 ± 23 ms) no se ve en un servo y se omite. Es parpadeo voluntario; el espontáneo podría ser más corto (**no verificado**) |
| Sacadas de fijación | cada ~1,1 s (gamma, k = 2), ±10 % lateral y ±6 % vertical del rango; 12 % de las veces, una mirada de exploración más amplia que vuelve | Diseño escalado a lo que el servo resuelve (Lee 2002; Engbert & Kliegl 2004) |
| Respiración | 14/min, variando lento; inspiración 40 % del ciclo; ±6 % de `cuello_adelante` (~2,7°) | 12–20/min es la convención clínica (**no verificado** en la fuente); amplitud de diseño |
| Deriva del cuello | Ornstein-Uhlenbeck, σ = 4 %, τ = 6 s | Uhlenbeck & Ornstein 1930 |

## Pendientes que salen de aquí
1. **Medir el recorrido del párpado** de la i2Head (issue #4). Si pasa de 60°, el MG90S a 4,8 V no cierra en 110 ms; a 6 V llega a ~750 °/s.
2. **Sentido de cierre en la cabeza real** (issue #4). En el gemelo ya se vio (18 dic): los cuatro párpados cierran hacia `min` y abren hacia `max`; los dos ojos giran igual con el mismo valor (lateral `max` = hacia la izquierda del robot, vertical `max` = arriba), y los pistones laterales del cuello ladean la cabeza solo con valores opuestos.
3. **Medir en la Pi 3B** la CPU y la RAM del mezclador ([RNF-04](../requisitos.md#rnf-04-la-pi-no-se-ahoga)).

## Fuentes
Los 22 DOI se verificaron en Crossref el 18 dic 2026, dos veces. Las cifras salen del resumen (PubMed, Semantic Scholar u OpenAlex) o del texto completo, según se indica; lo que no se pudo leer está marcado.

| Fuente | DOI o enlace | Qué aporta |
|---|---|---|
| Doughty 2001, *Optometry and Vision Science* | [10.1097/00006324-200110000-00011](https://doi.org/10.1097/00006324-200110000-00011) | Parpadeos/min: mirada al frente 8–21, conversando 10,5–32,5 (resumen) |
| Bentivoglio et al. 1997, *Movement Disorders* | [10.1002/mds.870120629](https://doi.org/10.1002/mds.870120629) | Reposo 17/min, conversación 26, lectura 4,5 (resumen) |
| Kwon et al. 2013, *J. R. Soc. Interface* | [10.1098/rsif.2013.0227](https://doi.org/10.1098/rsif.2013.0227) | Cierra en ≈110 ms, 58 ± 4 ms cerrado, 97 % abierto a los 299 ± 8 ms; parpadeo completo 572 ± 25 ms con la cola lenta (texto completo en PMC) |
| Trutoiu et al. 2011, *ACM TAP* | [10.1145/2010325.2010327](https://doi.org/10.1145/2010325.2010327) | El parpadeo asimétrico, con los datos humanos y cierre completo, se ve más natural que las curvas de manual (resumen) |
| Evinger et al. 1991, *IOVS* 32(2) | PMID 1993591 (sin DOI) | El cierre es activo y la apertura la hace otro músculo |
| Lee, Badler & Badler 2002, «Eyes alive», *ACM TOG* | [10.1145/566654.566629](https://doi.org/10.1145/566654.566629) | Compara ojos fijos, sacadas al azar y sacadas con modelo estadístico (resumen); cuál se vio más natural: **no verificado** (el resumen no lo dice) |
| Martinez-Conde et al. 2004 y 2013, *Nat. Rev. Neurosci.* | [10.1038/nrn1348](https://doi.org/10.1038/nrn1348) · [10.1038/nrn3405](https://doi.org/10.1038/nrn3405) | Microsacadas (cifras **no verificadas** en el texto) |
| Otero-Millan et al. 2008, *J. Vision* | [10.1167/8.14.21](https://doi.org/10.1167/8.14.21) | Sacadas y microsacadas son un continuo, con periodo refractario |
| Engbert & Kliegl 2004, *Psychological Science* | [10.1111/j.0956-7976.2004.00697.x](https://doi.org/10.1111/j.0956-7976.2004.00697.x) | Las microsacadas equilibran la deriva del ojo durante la fijación (título; cifras no leídas) |
| Bahill et al. 1975, «The main sequence» | [10.1016/0025-5564(75)90075-9](https://doi.org/10.1016/0025-5564(75)90075-9) | Duración de una sacada según su amplitud |
| Perlin 1985 y 2002 | [10.1145/325165.325247](https://doi.org/10.1145/325165.325247) · [10.1145/566654.566636](https://doi.org/10.1145/566654.566636) | Ruido coherente |
| Uhlenbeck & Ornstein 1930, *Phys. Rev.* | [10.1103/PhysRev.36.823](https://doi.org/10.1103/PhysRev.36.823) | Proceso que deriva y vuelve a su media |
| Egges et al. 2004 | [10.1109/pccga.2004.1348342](https://doi.org/10.1109/pccga.2004.1348342) | Movimiento en reposo de personajes en tiempo real |
| Pan et al. 2020, IROS (Disney Research) | [10.1109/iros45743.2020.9341297](https://doi.org/10.1109/iros45743.2020.9341297) | Capas por subsunción para la mirada de un robot |
| Al Moubayed et al. 2012 (Furhat) | [10.1007/978-3-642-34584-5_9](https://doi.org/10.1007/978-3-642-34584-5_9) | Cabeza robótica social (detalle de capas **no verificado**) |
| Breazeal 2003 (Kismet), *IJHCS* | [10.1016/S1071-5819(03)00018-1](https://doi.org/10.1016/S1071-5819(03)00018-1) | Robot social expresivo |
| Kopp et al. 2006 (BML) | [10.1007/11821830_17](https://doi.org/10.1007/11821830_17) | Conducta por canales con sincronización |
| Ribeiro & Paiva 2012, HRI | [10.1145/2157689.2157814](https://doi.org/10.1145/2157689.2157814) | Principios de animación aplicados a robots |
| Takayama et al. 2011, HRI | [10.1145/1957656.1957674](https://doi.org/10.1145/1957656.1957674) | Mostrar anticipación y reacción cambia cómo se percibe al robot (resumen, N = 273) |
| Terzioglu et al. 2020, HRI | [10.1145/3319502.3374829](https://doi.org/10.1145/3319502.3374829) | La respiración mejora la percepción del robot (resumen) |
| Iimori et al. 2023, RO-MAN | [10.1109/RO-MAN57019.2023.10309625](https://doi.org/10.1109/RO-MAN57019.2023.10309625) | Parpadear en las pausas ayudó a entender al robot; un parpadeo mal diseñado puede bajar la simpatía (resumen) |
| MyRobotLab | [github.com/MyRobotLab/myrobotlab](https://github.com/MyRobotLab/myrobotlab) (Apache-2.0) | Cómo parpadea hoy el InMoov |
| Ficha del MG90S | [towerpro.com.tw/product/mg90s-3](https://www.towerpro.com.tw/product/mg90s-3/) | 0,10 s/60° a 4,8 V; 0,08 s/60° a 6 V; banda muerta 1 µs (revisada el 18 dic) |

## Palabras
- **Sacada:** salto rápido de los ojos de un punto a otro. **Microsacada:** una sacada muy chica (< 1°) que se hace sin querer al mirar fijo.
- **Log-normal:** forma de repartir tiempos al azar donde casi todos están cerca del típico, pero a veces sale uno largo; nunca negativos.
- **Ornstein-Uhlenbeck:** un paseo al azar que siempre tiende a volver al centro; sirve para movimientos lentos que no se escapan.
- **Override:** una capa que, mientras está activa, reemplaza lo que dicen las de abajo.

Relacionado: [especificación del mezclador](../especificaciones/animacion-en-reposo.md) · [etapas](../etapas.md) · Up: [documentación](../README.md)
