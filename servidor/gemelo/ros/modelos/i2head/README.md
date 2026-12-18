# Cabeza i2Head: mecanismo, servos, cuello, tornillería y piel

Es la cabeza que armó el lab. El gemelo dibuja las **piezas impresas reales** (las STL oficiales de InMoov) en su lugar, con **sus 20 servos y sus brazos** (mallas nuestras, sacadas de la ficha de cada modelo), sobre el **cuello real** (piezas oficiales más la base que diseñó Vicente), con **264 tornillos, tuercas y arandelas** y encima la **piel de silicona**. La piel y la tornillería se prenden y apagan en el visor. Todo se mueve con nuestros 20 servos: 4 del cuello y 16 de la cara. Se usa con `GEMELO_MODELO=i2head` (valor por defecto).

Las piezas están ordenadas en **4 subensambles**, como se arma la cabeza real: cuello, cráneo, boca y cara, ojos (carpeta `ensamble/`).

```mermaid
flowchart LR
  S["STL oficiales<br/>inmoov.fr"] --> B["bajar.sh"]
  A["2 pupilas<br/>modelo de Artur"] --> B
  B --> C["separar.py<br/>corta STL con varias piezas"]
  MO["2 moldes de la piel<br/>inmoov.fr"] --> P["piel/generar_piel.py"]
  F["cotas de la ficha<br/>de 2 modelos de servo"] --> SV["servos/modelo_servo.py<br/>servos y brazos"]
  N["cotas de las normas ISO/DIN"] --> T["tornilleria/tornilleria.py"]
  C --> M["/opt/modelos/.../meshes"]
  P --> M
  SV --> M
  T --> M
  L["STL del lab<br/>(carpeta del servidor)"] -.->|"compose las monta"| M
  E["ensamble.yaml + ensamble/*.yaml<br/>dónde va cada pieza y tornillo"] --> G["herramientas/generar_urdf.py"]
  G --> U["3 capas: mecanismo, piel y tornillería<br/>+ factores servo → pieza"]
  M --> V["Visor 3D"]
  U --> V
```
Todo lo de arriba pasa al construir el contenedor `ros`, salvo las piezas del lab, que se montan desde el servidor.

**Colores:** gris = estructura y cráneo; naranjo = mandíbula, pistones del cuello y tapa trasera de la base; rojo = labio y placas de los servos del cuello; rosado = mejillas; verde oscuro = cejas y soportes de servos; verde claro = frente; azul = párpados, mecanismo de los ojos y bloque de la columna; celeste = iris; blanco = globos de los ojos y dientes; negro = pupilas; amarillo = engranajes y tornillos del cuello; verde azulado = placa del cuello y tablero PCA9685; gris oscuro = servos y sus brazos; gris metálico = tornillería; color piel = silicona.

## Qué hay en esta carpeta
| Archivo | Qué hace |
|---|---|
| `ensamble.yaml` | Cada articulación (eje, pivote, rango de la pieza), las bielas del cuello, los colores, la lista de subensambles y la piel. Lo lee `generar_urdf.py`. |
| `ensamble/cuello.yaml`, `craneo.yaml`, `boca_cara.yaml`, `ojos.yaml` | Un archivo por subensamble: dónde va cada pieza (posición y giro), su tornillería, las fuentes del rearmado y lo que quedó pendiente. |
| `tornilleria/tornilleria.py` + `cotas.yaml` | Dibuja cada tornillo, tuerca y arandela desde las cotas de su norma (CC0). Corre al construir. |
| `bajar.sh` | Baja las mallas oficiales al construir el contenedor `ros` y las deja como paquete ROS `inmoov_i2head` en `/opt/modelos`. Crea además el paquete `inmoov_lab`, que apunta a la carpeta montada con las piezas del lab. |
| `separar.py` | Algunas STL traen varias piezas juntas (las dos cejas, todo un ojo). Las corta en `Pieza-c0.stl`, `Pieza-c1.stl`, … y revisa que cada pieza calce con la caja anotada en `ensamble.yaml`. Python puro. |
| `piel/generar_piel.py` | Saca la piel de los moldes (ver abajo). Corre en una etapa aparte del `Dockerfile`. |
| `piel/parametros.yaml` | Cómo se cierra el molde, dónde va la piel, el corte de la mandíbula y los agujeros de ojos y boca. |
| `servos/modelo_servo.py` | Dibuja los servos (cuerpo, orejas con agujeros, tapa y estriado del eje) y sus brazos, y escribe `servo_<modelo>.stl` y `brazo_<tipo>.stl`. Corre en la misma etapa que la piel. |
| `servos/servodim.py` | Las cotas de cada modelo de servo, cada una con su fuente, y las de los brazos (supuestas). |

## De dónde sale cada cosa
| Qué | Fuente | Licencia |
|---|---|---|
| 41 STL (85 piezas una vez cortadas; `PCA9685supportV1` se baja pero no se dibuja: es la versión anterior del soporte del tablero) | [inmoov.fr](https://inmoov.fr/wp-content/uploads/stl/), carpetas `i2Head/`, `i2Eyes/` y `Neck/` (Gaël Langevin) | CC BY-NC |
| Posición de las piezas de la cabeza | Alineada por ICP contra el modelo de Artur Fedjukevits ([inmoov_ros2](https://github.com/Artur-Fedjukevits/inmoov_ros2), commit `73c584b`); las que Artur no tiene (tapa superior, segundo EarLock, piñón de giro, biela de la mandíbula, iris) se ubicaron por sus agujeros, engranes y simetría | — |
| Ejes, pivotes y rangos de las 16 articulaciones de la cara | `inmoov_i2.urdf.xacro` de Artur, mismo commit | xacro GPL-3.0 |
| 2 pupilas (la cámara del ojo) | Mallas OBJ de Artur, mismo commit | CC BY-NC 4.0 |
| Base del cuello: 6 STL (10 piezas) | Diseño de **Vicente**, Drive del lab («Piezas modificadas»). **No son públicas**: no están en git ni se bajan; se montan desde el servidor ([`../lab/README.md`](../lab/README.md)) | del lab |
| Posición de las piezas del cuello | Las STL de Vicente vienen en el marco de su ensamble; la columna, la rótula, los pistones y las placas oficiales se calzaron por agujeros, ejes y contra el modelo de Artur (0,3–0,6 mm) | — |
| Servos: 3 mallas (TowerPro MG90S, servo rojo de 20 kg y MG996R) y 3 de brazos | **Propias**: las genera `servos/modelo_servo.py` desde las cotas de la ficha de cada modelo (fuentes en `servos/servodim.py`; las de los brazos son supuestas). No se usaron modelos de terceros: los de GrabCAD y similares piden cuenta y no dejan redistribuirlos | CC0 |
| Tornillería: una STL por norma × métrica × largo (30 hoy) | **Propia**: la genera `tornilleria/tornilleria.py` desde las cotas de las normas, con su fuente en `tornilleria/cotas.yaml` | CC0 |
| Dónde va cada tornillo y qué tornillo es | Rearmado por subensamble (18 dic 2026) siguiendo los tutoriales oficiales ([headi2](https://inmoov.fr/headi2/), [eyes-i2](https://inmoov.fr/eyes-i2/)), el doc del lab «01 - Modelos 3D» (cuello) y los agujeros de cada STL. Fuentes y pendientes al final de cada `ensamble/*.yaml` | — |
| Posición de los 20 servos, sus brazos, los adaptadores del servo de giro, el soporte del tablero PCA9685, los soportes de los servos de párpados y las bielas y rótulas de los ojos | Inferida de la geometría (17 dic 2026): orejas de cada servo sobre los agujeros de su alojamiento, ejes sobre el pivote o la biela que mueven. Cada pieza dice en qué se apoyó (`apoyo`) y con cuánto residuo (`error_mm`). Qué servo va dónde: [inmoov.fr/i2head-for-inmoov](https://inmoov.fr/i2head-for-inmoov) y [eyes-i2](https://inmoov.fr/eyes-i2) | — |
| Piel (2 STL) | Se **genera** de los moldes oficiales `OuterBottomMoldMaleV2` y `OuterTopMoldMaleV1` (carpeta `i2Head/`): derivada de ellos | CC BY-NC |

- **Ninguna malla se sube a este repo:** las oficiales y la piel son CC BY-NC (uso no comercial con atribución) y se descargan o generan al construir; las de los servos son nuestras (CC0) pero también se generan al construir, para no guardar binarios; las del lab quedan en el servidor. `ensamble.yaml` y `piel/parametros.yaml` solo traen números.
- **Por revisar:** los ejes y rangos vienen del xacro de Artur (GPL-3.0) y las posiciones se midieron contra sus mallas (CC BY-NC 4.0). Se citan aquí; falta confirmar con RNF-09 bajo qué licencia queda `ensamble.yaml`. Publicar las STL de Vicente necesita su OK.

## Qué tan confiable es
| Confianza | Piezas | Error típico |
|---|---|---|
| alta | 48: mandíbula, labio, mejillas, cejas, frente, engranajes, soportes, cráneo y tapa superior, columna del cuello, piezas de Vicente tal como vienen (también la pieza azul alta real), servos de mandíbula y frente | 0,1–0,6 mm |
| media | 74: ojos rearmados (base calzada en sus 4 agujeros, residuo ≤ 0,5 mm), párpados, cáscaras, placas y pistones del cuello, servos de ojos, párpados, cejas, mejillas, labio y del cuello, brazos de la cara, la piel | 0,3–3 mm |
| baja | 23: el soporte del servo central del cuello, los 8 brazos de los ojos y párpados (medidas del brazo supuestas), las cajas del PCA9685 y la bocina del servo de giro | — |

Cada tornillo trae también su `confianza` (34 alta, 157 media, 69 baja) y, si se dibuja con otra norma que la de la fuente, una `nota` que lo dice.

- **Choques (18 dic 2026):** las mallas se cruzaron con booleanos en la pose neutra. Quedan 4 roces de 0,5 a 0,9 mm, todos del diseño oficial y anotados en `pendiente:`: `NeckPlateV2` con 2 pistones (su patrón de agujeros es 4-8 % más grande que el de `NeckPlateHighV2`), la costura central de las 2 mitades de `TopBackskullV4` y el borde del tablero PCA9685 con la nuca. En el robot se aprietan o se lijan. Ninguna pieza queda flotando a más de 0,5 mm.
- **Fuera del dibujo:** la electrónica salvo el PCA9685 (el Arduino UNO, la cámara de los ojos y los cables), los insertos térmicos de la nuca, `NeckBoltsV2` y `ThroatHoleV3` (la base de Vicente los reemplaza) y la guía antigiro del pistón frontal (`NeckPistonFrontV2#1`): no hay de dónde sacar su posición sin inventarla. La lista completa está en `pendiente:` de cada `ensamble/*.yaml`.
- **La pieza gira menos que el servo.** En la cara la mueve una biela: el rango de cada articulación es el de la pieza (por ejemplo, la mandíbula abre 10°). `generar_urdf.py --factores` deja la relación para el puente MQTT: servo en neutro = pieza en reposo; servo en `max` = tope superior de la pieza; en `min`, tope inferior.
- **El signo está por calibrar** (reto E1-2): si al subir un servo la pieza va al revés que en el robot, cambia su `signo` en `ensamble.yaml`.

## El cuello
```mermaid
flowchart LR
  B["base (mesa)"] --> A["cuello_adelante<br/>asiente"] --> I["cuello_izq<br/>alabeo"] --> D["cuello_der<br/>fija"] --> G["cuello_giro<br/>gira la cabeza"] --> C["cabeza"]
  B -.-> P["3 pistones<br/>(copian a adelante e izq)"]
```
- **Orden real:** el giro va **arriba** (el servo está en la nuca y su piñón rueda sobre el `MainGear`), así que la placa del cuello no gira con la cabeza.
- **cuello_izq y cuello_der son un solo movimiento:** los dos pistones laterales empujan juntos, uno al revés del otro, y dan un solo alabeo. En el URDF el alabeo es `cuello_izq` y `cuello_der` es una articulación fija de largo cero. El puente promedia los dos servos (el derecho con signo opuesto), así que la cabeza se inclina del todo solo si los dos se mueven en espejo, como en el robot.
- **Pistones:** son articulaciones prismáticas con `<mimic>`: suben o bajan por su tornillo 45,9 mm (el frontal) o 36,2 mm (los laterales) por radián de cabeceo o alabeo. `robot_state_publisher` las calcula y el puente también las publica.
- **Pieza azul alta (18 dic 2026):** con la pieza azul original los 3 pistones quedaban a 0–1 mm del fondo de su rosca, justo lo que contó Vicente; él la hizo más alta. Su STL real (Drive del lab) sube el asiento de `NeckV3` **30,0 mm**: la base baja 28,45 mm respecto de la cabeza, la columna `NeckV3` sube 1,55 mm para que calce su traba M3, y los pistones quedan en b = 41,3 mm (laterales, rosca útil 12,5–77,8) y 43,4 mm (frontal, 12,5–85). Con ±20° de cabeza van de 29 a 54 mm y de 27 a 59 mm: caben enteros. Ver [`../lab/README.md`](../lab/README.md).
- **Servos del cuello:** los 3 son MG996R (compra del lab), en las cunas de Vicente; se dibujan con las cotas del JX PDI-6221MG (mismo formato). El de giro es el rojo de 20 kg·cm y 270° de la nuca.
- **Cuánto gira la pieza por grado de servo** (`relacion` en `ensamble.yaml`): cabeceo 0,37 y alabeo 0,36 rad por rad (por el paso de los tornillos helicoidales: 108 y 81 mm por vuelta). El giro es 1:1 por los engranajes, pero el servo es de **270°** (`carrera_grados: 270` en `config/servos.yaml`): un grado de mando son 1,5° reales.
- **Por preguntar o medir en el robot:** cómo se fija `NeckV3` a la pieza azul alta: sus agujeros Ø4,0 miden 51 mm y el lab solo compra M3 de hasta 25 mm; el gemelo pone un M4x50 roscado en la azul, sin tuerca (supuesto: debajo del agujero está la pared maciza de `SoporteGeneralCabeza`, donde un M3x65 con tuerca no cabe).

## Servos y brazos
Los servos no tienen STL oficial, así que los dibujamos nosotros con las cotas de la ficha (`servos/servodim.py`): cuerpo, orejas con sus agujeros, tapa del eje y estriado. Son mallas propias, licencia **CC0**.

**Electrónica:** el robot del lab no lleva Nervo Board: tiene un PCA9685 de 16 canales (en el cráneo, dibujado como cajas sobre `PCA9685ConnectV2`) y un Arduino UNO, controlados con MyRobotLab (doc «02 - Diagrama eléctrico»). Nada del gemelo dibuja una Nervo Board. Van en la capa mecanismo (gris oscuro): los de la cabeza fijos a la cabeza, los del cuello a la base.

| Modelo | Cuántos se dibujan | Dónde | Cotas |
|---|---|---|---|
| TowerPro MG90S (13,4 g) | 15 | 4 de los ojos (2 por ojo, bajo la base), 4 de los párpados (en el soporte lateral), 2 de la frente, 2 de las cejas (en `EyebrowSupportV3`), 2 de las mejillas y 1 del labio (en `TeethTopHolderV3`) | 22,5 × 12 mm y orejas de 32,5 mm de punta a punta (ficha TowerPro); alto del cuerpo y de las orejas del SG90 (mismo formato; la ficha acota 21 mm a la oreja, pero no cuadra con su alto total: por medir); agujeros a 28,0 mm, medidos en las piezas |
| Servo digital rojo, 20 kg·cm, 270° (sin marca) | 2 | mandíbula (sobre SkullServoFixV5) y giro del cuello (en la nuca, sobre el ServoGear) | sin ficha: se dibuja con las cotas del JX PDI-6221MG, 40,5 × 20,2 × 38 mm (mismo formato estándar); agujeros 48,5 × 9,5 mm, medidos en SkullServoFixV5 |
| TowerPro MG996R | 3 | cuello: adelante, izquierdo y derecho, en las cunas de Vicente | 40,7 × 19,7 × 42,9 mm (ficha TowerPro); se dibuja con las mismas cotas que el rojo, para no mover lo ya calzado |

Qué modelo va en cada servo sale del doc del lab «02 - Diagrama eléctrico» (TABLA 1 de materiales ocupados y TABLA 2 por código). El tutorial de inmoov.fr pide JX PDI-1109MG y 6221MG; el lab montó estos.

**Encaje del MG90S (18 dic 2026):** en las 15 poses, el MG90S entra en su alojamiento igual que el 1109MG (≤ 0,5 mm de roce: tolerancia de impresión). La única diferencia son los 2 servos laterales de los ojos: las orejas, 0,3 mm más largas (32,5 mm), tocan 0,4 mm la pared de `Eye-*-BaseV5`. El paso de los agujeros (28,0 mm) no está en la ficha: se midió en las piezas.

- **Brazos (horns):** 16 en total. Los de cejas, mejillas, labio y frente son de 1 aspa (agujeros a 8 y 11 mm) y giran con su pieza; los 8 de ojos y párpados son el mismo brazo cortado a 8 mm, donde se apoyan las bielas y tirantes; el de la mandíbula es un disco. Todos llevan el agujero central y el estriado del eje (Ø4,8 en el MG90S), así que se ve cómo calzan. Sus medidas son **supuestas** (no hay ficha): medir un brazo real con pie de metro y corregir `BRAZOS` en `servos/servodim.py`.
- **Mandíbula y giro del cuello** llevan el servo «rojo, 20 kg·cm, 270°» (Vicente, 17 dic 2026, y TABLA 1 del lab): los dos tienen `carrera_grados: 270` en `config/servos.yaml`. En el giro cambia la relación servo → pieza (1,5° reales por grado de mando); en la mandíbula no, porque `min` y `max` se calibran en grados de mando y llevan la pieza a sus topes. Su bocina en cruz es una malla propia (`brazo_cruz_rojo-20kg.stl`, de `servos/modelo_servo.py`: buje Ø9 con estriado Ø5,9 y 2 brazos de 19 mm con agujeros a 7,4 mm), y el tablero PCA9685 como cajas (tablero, pines y bornera, medidas del PCB de Adafruit).
- **`servo:`** en cada servo dice qué articulación mueve; `eje_salida_mm` y `eje_dir`, dónde queda la punta del eje. Son datos: `generar_urdf.py` no los usa. Los ejes de cejas (23,5° hacia afuera), mejillas (12,5°), labio y frente salen ahora del eje de su servo.
- **Al mover ojos y párpados**, las bielas giran con la pieza que empujan y no con el brazo del servo: pueden rozarse 1–2 mm.

Para generarlos en tu computador:
```bash
cd servidor/gemelo/ros/modelos/i2head/servos
uv run --python 3.12 --with numpy==2.5.5 --with trimesh==5.2.5 --with manifold3d==4.0.0 python modelo_servo.py /tmp/servos
```

## Piel de silicona
La piel real se cuela entre los moldes; aquí se hace igual, en el computador, cada vez que se construye el contenedor (~10 s, ~1,5 GB de RAM):
1. Se cierra el molde: la tapa (`OuterTopMoldMaleV1`) va sobre el inferior (`OuterBottomMoldMaleV2`) con una matriz fija, calculada calzando sus bordes y los 4 pernos de cierre (residuo < 0,1 mm).
2. El molde se rellena en vóxeles de 1 mm y el hueco que encierra es la silicona; su borde exterior es la cara.
3. Se ubica sobre la cabeza con otra matriz fija (calzada contra las piezas de la cara suponiendo 4 mm de silicona: 2,6 mm de error medio).
4. **Agujeros:** los **ojos** se abren con una elipse delante de cada globo (centro = pivotes de los ojos en el ensamble, 1,5 mm más abajo; 17,0 × 11,8 mm de semiejes: con el ojo rearmado, ~4 mm más adelante, el globo queda a ≥ 0,9 mm del borde) y la **boca** con una elipse de 21 × 3,5 mm sobre la línea de los labios. La parte bajo la boca (`piel_mandibula.stl`) se mueve con la mandíbula, así que al abrirla la boca se abre.
5. Se simplifica a ~58 mil triángulos en total.

Para cambiar los agujeros, el corte o la resolución, edita `piel/parametros.yaml` y reconstruye. Para probarlo en tu computador (con [uv](https://docs.astral.sh/uv/)):
```bash
cd servidor/gemelo/ros/modelos/i2head
uv run --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 --with trimesh==5.2.5 --with scikit-image==0.26.0 \
  --with fast-simplification==0.2.0 --with pyyaml==6.0.2 \
  python piel/generar_piel.py /tmp/moldes ensamble.yaml piel/parametros.yaml /tmp/piel
```

## Subensambles
```mermaid
flowchart LR
  E["ensamble.yaml<br/>articulaciones, bielas, colores, piel"] --> J["generar_urdf.py junta"]
  CU["ensamble/cuello.yaml<br/>25 piezas, 82 tornillos"] --> J
  CR["ensamble/craneo.yaml<br/>33 piezas, 49 tornillos"] --> J
  BC["ensamble/boca_cara.yaml<br/>35 piezas, 65 tornillos"] --> J
  OJ["ensamble/ojos.yaml<br/>52 piezas, 68 tornillos"] --> J
```
1. **Cuello:** todo lo que no gira con la cabeza: la base de Vicente, `Neck/`, los 3 servos MG996R, el `MainGear` con sus placas y el anillo `RingV2`.
2. **Cráneo:** `GearHolder` y `FaceHolder`, cáscaras y orejeras, la nuca con el servo de giro, su bocina y adaptadores, y el tablero PCA9685.
3. **Boca y cara:** mandíbula, dientes, labio, mejillas, cejas y frente con sus servos y brazos.
4. **Ojos:** las dos i2Eyes con sus 8 servos, brazos, bielas y tirantes.

Cada archivo se rearmó el 18 dic 2026 siguiendo paso a paso el tutorial oficial, con el criterio de que **ninguna pieza quede en el aire**: si una pieza no tocaba nada, faltaba algo (un brazo, un servo, un tornillo) o su pose estaba mal. Al final de cada archivo, `fuentes:` dice qué se leyó y `pendiente:` qué falta medir. `generar_urdf.py`, `separar.py` y `bajar.sh` juntan los archivos; un nombre repetido es un error. Las articulaciones quedan en `ensamble.yaml` porque la cadena cinemática es una sola.

**Cuando dos subensambles dijeron cosas distintas** (18 dic 2026), mandó la geometría:
- `RingV2`: cráneo y cuello coinciden: va atornillado al `MainGear` (eslabón `cuello_der`), no gira con la cabeza. Sus tornillos son los 4 M3 radiales del cuello (los 4 agujeros calzan a < 0,1 mm); el cráneo había puesto 2.
- `MainGear` ↔ `NeckPlateHigh`: el tutorial dice «3 × 16 mm»; los agujeros miden Ø3,7 y el alojamiento de la cabeza Ø8,8, así que quedan los M4 × 12 del cuello.
- Servo de la mandíbula: los dos pusieron los mismos 4 tornillos de oreja; quedan los del cráneo.
- `SkullServoFixV5`: boca y cara vio 1,1 mm de luz con `ForHeadSupportV2`; el cráneo lo calzó con sus 4 tornillos a `servoAdapter`, `GearHolder` y `LowBack`. Se deja donde lo puso el cráneo (moverlo arrastra los servos de mandíbula y giro y el PCA9685).

## Tornillería
Tercera capa del visor, **Tornillería** (`/tornilleria_description`): 264 tornillos, tuercas y arandelas, cada uno pegado al eslabón de la pieza que lo lleva, así que se mueven con ella. Mallas propias (**CC0**) que dibuja `tornilleria/tornilleria.py` al construir, una por cada norma × métrica × largo, desde las cotas de su norma; la salida es la misma byte a byte en cada construcción.

| Norma | Qué es | Dónde |
|---|---|---|
| ISO 4762 | Allen de cabeza cilíndrica | cuello, dientes, `TeethTopHolder` |
| ISO 7380 | Allen de cabeza botón | `EyebrowSupport`; también dibuja los tornillos de los brazos de servo (≈ ISO 7045) |
| ISO 10642 / ISO 7046 | Avellanados (Allen / cruz) | `TopTeeth`, soportes de párpados; ISO 7046 M2 dibuja también los ISO 7050 ST2,2 |
| DIN 7981 (= ISO 7049) | Autorroscante alomado para plástico | la mayoría: orejas de servos, cráneo, ojos |
| ISO 4032 / ISO 7089 | Tuerca / arandela | donde la fuente pide tuerca |

- **Cotas:** `tornilleria/cotas.yaml`, cada tabla con su fuente (fasteners.eu, fasten.it, RS, amesweb) y medida contra STEP de McMaster. Cuando la fuente pide una medida que no está (autorroscantes «1,5 mm» o «2,5 mm» del lab), se dibuja la de la tabla más cercana y la `nota` del tornillo lo dice (89 de 264).
- **Formato** en `ensamble/*.yaml`: `cabeza_mm` (cara de apoyo de la cabeza), `dir` (hacia la punta), `eslabon`, `une` (qué piezas junta), `norma_fuente` (lo que dice el tutorial) y `confianza`.
- **Probarlo en tu computador:** `uv run --python 3.12 --with numpy==2.5.5 --with trimesh==5.2.5 --with manifold3d==4.0.0 --with pyyaml==6.0.2 python tornilleria/tornilleria.py --prueba ensamble/*.yaml -o /tmp/t` (revisa cotas, que cada malla sea cerrada y que dos corridas den lo mismo).

## Cambiar algo
1. Edita `ensamble/<subensamble>.yaml` (una pieza o un tornillo), `ensamble.yaml` (un `signo`, un eje o un color) o `piel/parametros.yaml`.
2. En el servidor: `sudo docker compose up -d --build` (el ensamble se copia y la piel, los servos y la tornillería se generan al construir).
