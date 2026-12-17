# Cabeza i2Head: el mecanismo impreso

Es la cabeza que armó el lab. El gemelo dibuja las **piezas impresas reales** (las STL oficiales de InMoov) en su lugar, y las mueve con nuestros 20 servos: 4 del cuello y 16 de la cara. Se usa con `GEMELO_MODELO=i2head` (valor por defecto).

```mermaid
flowchart LR
  S["STL oficiales<br/>inmoov.fr"] --> B["bajar.sh<br/>(al construir el contenedor)"]
  A["2 pupilas<br/>modelo de Artur"] --> B
  B --> C["separar.py<br/>corta STL con varias piezas"]
  C --> M["/opt/modelos/share/inmoov_i2head/meshes"]
  E["ensamble.yaml<br/>dónde va cada pieza"] --> G["herramientas/generar_urdf.py"]
  G --> U["URDF + factores servo → pieza"]
  M --> V["Visor 3D"]
  U --> V
```

**Colores:** gris = estructura y cráneo; naranjo = mandíbula; rojo = labio; rosado = mejillas; verde oscuro = cejas; verde claro = frente; azul = párpados y mecanismo de los ojos; blanco = globos de los ojos y dientes; negro = pupilas; amarillo = engranaje de giro.

## Qué hay en esta carpeta
| Archivo | Qué hace |
|---|---|
| `ensamble.yaml` | Dónde va cada pieza (posición y giro) y cada articulación (eje, pivote, rango de la pieza). Lo lee `generar_urdf.py`. |
| `bajar.sh` | Baja las mallas al construir el contenedor `ros` y las deja como paquete ROS `inmoov_i2head` en `/opt/modelos`. |
| `separar.py` | Algunas STL traen varias piezas juntas (las dos cejas, todo un ojo). Las corta en `Pieza-c0.stl`, `Pieza-c1.stl`, … y revisa que cada pieza calce con la caja anotada en `ensamble.yaml`. Python puro. |

## De dónde sale cada cosa
| Qué | Fuente | Licencia |
|---|---|---|
| 27 STL (50 piezas una vez cortadas) | [inmoov.fr](https://inmoov.fr/wp-content/uploads/stl/), carpetas `i2Head/`, `i2Eyes/` y `Neck/` (Gaël Langevin) | CC BY-NC |
| Posición de cada pieza | Alineada por ICP contra el modelo de Artur Fedjukevits ([inmoov_ros2](https://github.com/Artur-Fedjukevits/inmoov_ros2), commit `73c584b`): cada STL oficial se calzó sobre su pieza en ese modelo | — |
| Ejes, pivotes y rangos de las 16 articulaciones de la cara | `inmoov_i2.urdf.xacro` de Artur, mismo commit | xacro GPL-3.0 |
| 2 pupilas (la cámara del ojo) | Mallas OBJ de Artur, mismo commit: la STL oficial del iris no tiene par en su modelo | CC BY-NC 4.0 |
| Cuello (3 cilindros grises) | Provisional: falta el CAD de la base de cuello que diseñó Vicente | — |

- **Las mallas no se suben a este repo** (CC BY-NC, uso no comercial con atribución): `bajar.sh` las descarga al construir. `ensamble.yaml` solo trae números.
- **Por revisar:** los ejes y rangos vienen del xacro de Artur (GPL-3.0) y las posiciones se midieron contra sus mallas (CC BY-NC 4.0). Se citan aquí; falta confirmar con RNF-09 bajo qué licencia queda `ensamble.yaml`.

## Qué tan confiable es
| Confianza | Piezas | Error típico |
|---|---|---|
| alta | 32: mandíbula, labio, mejillas, cejas, frente, engranaje, soportes y cráneo delantero | 0,1–0,5 mm |
| media | 20: ojos y párpados (Artur usa un remix parecido), una ceja, cáscara trasera, placa del cuello, SkullServoFix (ubicada por sus agujeros, ±2 mm de altura) y las 2 pupilas | 0,5–0,9 mm |
| baja | 2: las mitades de la tapa superior `TopskullV5` (no se dibujan) | 1–4 mm |

- **Fuera del dibujo:** la tapa superior (`TopskullV5`, confianza baja: la cabeza queda abierta arriba, lo que deja ver el mecanismo); el segundo `EarLockV1`, el `ServoGearV2`, la biela de la mandíbula (`JawPistonV1NoSupport`), iris, bielas y tornillos de los ojos y la electrónica: no están en el modelo de Artur, así que no hay de dónde sacar su posición. No se inventaron.
- **La pieza gira menos que el servo.** La mueve una biela: el rango de cada articulación es el de la pieza (por ejemplo, la mandíbula abre 10°, la ceja izquierda va de −30° a +20°). `generar_urdf.py --factores` deja la relación para el puente MQTT: servo en neutro = pieza en reposo; servo en `max` = tope superior de la pieza; en `min`, tope inferior.
- **El signo está por calibrar** (reto E1-2): hoy todos los `signo` son `+1`. Si al subir un servo la pieza va al revés que en el robot, cambia su `signo` a `-1` en `ensamble.yaml`.

## Piel de silicona
Hoy la capa **Piel** de este modelo **está vacía**: apagarla o prenderla no cambia nada. Se intentó sacar la cara desde los moldes oficiales (`OuterTopMold*`, `OuterBottomMold*`, `InnerMiddleMoldV1`, `InnerSidesMoldV1`), pero cada molde viene en su propio marco (por ejemplo `OuterBottomMoldFemaleV2` está corrido casi 1 m del macho) y no hay una referencia común con la cabeza para ubicar la piel sin adivinar. Queda pendiente: alinear la cavidad del molde exterior contra la cara.

## Cambiar algo
1. Edita `ensamble.yaml` (por ejemplo, un `signo` o un color).
2. En el servidor: `sudo docker compose up -d --build` (el ensamble se copia al construir).
