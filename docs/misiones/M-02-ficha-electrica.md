---
title: "M-02: ficha eléctrica de la cabeza"
date: 2026-11-26
tags: [mision, hardware, servos, potencia]
nivel: tecnico
---
# M-02: ficha eléctrica de la cabeza

**Objetivo:** dejar anotado qué modelo es cada servo, qué rango tiene, cómo se alimenta la cabeza y cuánto consume en reposo.
**Por qué importa:** el firmware y la calibración necesitan saberlo. Un servo de 270° tratado como uno de 180° gira a otra posición que la pedida, y una fuente que no alcanza reinicia el Uno a media demo.
**Para qué:** hito H1 de la [hoja de ruta](../hoja-de-ruta.md). Cumple los puntos 2 y 4 de [RNF-01](../requisitos.md#rnf-01-cableado-seguro). Depende de M-01, porque usa su sketch para mover el cuello.
**Tiempo:** ~1,5 h · ★ · 1 o 2 personas

## Materiales
| Qué | Nota |
|---|---|
| Multímetro | Voltaje y continuidad |
| Pinza amperimétrica del lab | Tiene que medir corriente continua (modo DC, símbolo A con una línea recta). Si solo mide alterna, usa el multímetro (paso 5) |
| Celular | Fotos |
| Notebook con el sketch `prueba_cuello` de M-01 | Para mover el cuello |

## Seguridad
- Se mide con la fuente enchufada: no toques los bornes con las dos puntas a la vez y no cambies cables con la fuente encendida.
- El multímetro en serie, en la escala de 10 A, aguanta pocos segundos a corriente alta. Úsalo solo con la cabeza en reposo.

## Pasos
1. **Modelo de cada servo.** Por la etiqueta o el tamaño, anota el modelo de los 20 servos: MG90S (chico, unos 23 × 12 mm), MG996R (grande, unos 40 × 20 mm, negro) o el rojo de 20 kg·cm y 270° (grande, sin marca: según el doc del lab, mandíbula y giro del cuello; anota la marca si tiene). Usa los códigos y nombres de la tabla de [hardware](../hardware/README.md#servos-20).
2. **Rango.** Si la etiqueta dice 180° o 270°, anótalo. Si no lo dice, escribe «no se sabe»: se mide al calibrar.
3. **Fuente.** Foto de la etiqueta de la fuente (voltaje y corriente máxima). Con el multímetro, mide el voltaje entre V+ y GND en el borne de cada PCA, con la cabeza en reposo.
4. **Tierra común.** Con el multímetro en continuidad, comprueba que GND de la fuente, GND del Uno y GND de cada PCA están unidos (debe sonar).
5. **Consumo en reposo.** Con la fuente enchufada y el cuello en 90° (escribe `n` en `prueba_cuello`), mide la corriente en el cable V+ que sale de la fuente: con la pinza en DC alrededor de ese cable, o con el multímetro en serie en la escala de 10 A.
6. **Consumo moviendo.** Con la pinza (no con el multímetro en serie), mide el máximo mientras escribes `2` (cuello adelante, el que carga más peso).
7. **Condensadores.** Foto de cada PCA donde se vea su condensador.

## Verificación
- [ ] Tabla con los 20 servos: código, nombre, modelo y rango (180°, 270° o «no se sabe»).
- [ ] Voltaje en el V+ de cada PCA, entre 5 y 6 V.
- [ ] Tierra común comprobada con continuidad.
- [ ] Corriente en reposo y moviendo el cuello, con el instrumento que usaste.
- [ ] Fotos de la fuente y de los dos PCA.

## Si algo falla
- **El voltaje en V+ baja de 5 V al mover un servo:** la fuente o el cable no dan abasto. No sigas moviendo y anótalo en el issue.
- **La continuidad no suena entre dos GND:** falta la tierra común. Anota cuáles y avisa antes de mover servos.

## Entrega
En el issue de M-02, la tabla y las fotos. Si sabes hacer un PR, agrega las columnas «Modelo» y «Rango» a la tabla de [hardware](../hardware/README.md#servos-20); si no, quien coordina la pasa al repo.

Up: [misiones](README.md)
