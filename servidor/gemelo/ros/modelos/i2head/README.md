# Cabeza i2Head: mecanismo, servos, cuello y piel

Es la cabeza que armó el lab. El gemelo dibuja las **piezas impresas reales** (las STL oficiales de InMoov) en su lugar, con **12 de sus servos** (mallas nuestras, sacadas de la ficha de cada modelo), sobre el **cuello real** (piezas oficiales más la base que diseñó Vicente), y encima la **piel de silicona**, que se prende y apaga en el visor. Todo se mueve con nuestros 20 servos: 4 del cuello y 16 de la cara. Se usa con `GEMELO_MODELO=i2head` (valor por defecto).

```mermaid
flowchart LR
  S["STL oficiales<br/>inmoov.fr"] --> B["bajar.sh"]
  A["2 pupilas<br/>modelo de Artur"] --> B
  B --> C["separar.py<br/>corta STL con varias piezas"]
  MO["2 moldes de la piel<br/>inmoov.fr"] --> P["piel/generar_piel.py"]
  F["cotas de la ficha<br/>de 2 modelos de servo"] --> SV["servos/modelo_servo.py"]
  C --> M["/opt/modelos/.../meshes"]
  P --> M
  SV --> M
  L["6 STL del lab<br/>(carpeta del servidor)"] -.->|"compose las monta"| M
  E["ensamble.yaml<br/>dónde va cada pieza"] --> G["herramientas/generar_urdf.py"]
  G --> U["2 capas: mecanismo y piel<br/>+ factores servo → pieza"]
  M --> V["Visor 3D"]
  U --> V
```
Todo lo de arriba pasa al construir el contenedor `ros`, salvo las piezas del lab, que se montan desde el servidor.

**Colores:** gris = estructura y cráneo; naranjo = mandíbula, pistones del cuello y tapa trasera de la base; rojo = labio y placas de los servos del cuello; rosado = mejillas; verde oscuro = cejas y soportes de servos; verde claro = frente; azul = párpados, mecanismo de los ojos y bloque de la columna; celeste = iris; blanco = globos de los ojos y dientes; negro = pupilas; amarillo = engranajes y tornillos del cuello; verde azulado = placa del cuello; gris oscuro = servos; color piel = silicona.

## Qué hay en esta carpeta
| Archivo | Qué hace |
|---|---|
| `ensamble.yaml` | Dónde va cada pieza (posición y giro), cada articulación (eje, pivote, rango de la pieza) y las bielas del cuello. Lo lee `generar_urdf.py`. |
| `bajar.sh` | Baja las mallas oficiales al construir el contenedor `ros` y las deja como paquete ROS `inmoov_i2head` en `/opt/modelos`. Crea además el paquete `inmoov_lab`, que apunta a la carpeta montada con las piezas del lab. |
| `separar.py` | Algunas STL traen varias piezas juntas (las dos cejas, todo un ojo). Las corta en `Pieza-c0.stl`, `Pieza-c1.stl`, … y revisa que cada pieza calce con la caja anotada en `ensamble.yaml`. Python puro. |
| `piel/generar_piel.py` | Saca la piel de los moldes (ver abajo). Corre en una etapa aparte del `Dockerfile`. |
| `piel/parametros.yaml` | Cómo se cierra el molde, dónde va la piel, el corte de la mandíbula y los agujeros de ojos y boca. |
| `servos/modelo_servo.py` | Dibuja los servos (cuerpo, orejas con agujeros, tapa y estriado del eje) y escribe `servo_<modelo>.stl`. Corre en la misma etapa que la piel. |
| `servos/servodim.py` | Las cotas de cada modelo de servo, cada una con su fuente. |

## De dónde sale cada cosa
| Qué | Fuente | Licencia |
|---|---|---|
| 41 STL (85 piezas una vez cortadas; `PCA9685supportV1` se baja pero no se dibuja: es la versión anterior del soporte del tablero) | [inmoov.fr](https://inmoov.fr/wp-content/uploads/stl/), carpetas `i2Head/`, `i2Eyes/` y `Neck/` (Gaël Langevin) | CC BY-NC |
| Posición de las piezas de la cabeza | Alineada por ICP contra el modelo de Artur Fedjukevits ([inmoov_ros2](https://github.com/Artur-Fedjukevits/inmoov_ros2), commit `73c584b`); las que Artur no tiene (tapa superior, segundo EarLock, piñón de giro, biela de la mandíbula, iris) se ubicaron por sus agujeros, engranes y simetría | — |
| Ejes, pivotes y rangos de las 16 articulaciones de la cara | `inmoov_i2.urdf.xacro` de Artur, mismo commit | xacro GPL-3.0 |
| 2 pupilas (la cámara del ojo) | Mallas OBJ de Artur, mismo commit | CC BY-NC 4.0 |
| Base del cuello: 6 STL (10 piezas) | Diseño de **Vicente**, Drive del lab («Piezas modificadas»). **No son públicas**: no están en git ni se bajan; se montan desde el servidor ([`../lab/README.md`](../lab/README.md)) | del lab |
| Posición de las piezas del cuello | Las STL de Vicente vienen en el marco de su ensamble; la columna, la rótula, los pistones y las placas oficiales se calzaron por agujeros, ejes y contra el modelo de Artur (0,3–0,6 mm) | — |
| Servos: 2 mallas (JX PDI-1109MG y JX PDI-6221MG) | **Propias**: las genera `servos/modelo_servo.py` desde las cotas de la ficha de cada modelo (fuentes en `servos/servodim.py`). No se usaron modelos de terceros: los de GrabCAD y similares piden cuenta y no dejan redistribuirlos | CC0 |
| Posición de los 12 servos, los adaptadores del servo de giro, el soporte del tablero PCA9685, los soportes de los servos de párpados y las bielas y rótulas de los ojos | Inferida de la geometría (17 dic 2026): orejas de cada servo sobre los agujeros de su alojamiento, ejes sobre el pivote o la biela que mueven. Cada pieza dice en qué se apoyó (`apoyo`) y con cuánto residuo (`error_mm`). Qué servo va dónde: [inmoov.fr/i2head-for-inmoov](https://inmoov.fr/i2head-for-inmoov) y [eyes-i2](https://inmoov.fr/eyes-i2) | — |
| Piel (2 STL) | Se **genera** de los moldes oficiales `OuterBottomMoldMaleV2` y `OuterTopMoldMaleV1` (carpeta `i2Head/`): derivada de ellos | CC BY-NC |

- **Ninguna malla se sube a este repo:** las oficiales y la piel son CC BY-NC (uso no comercial con atribución) y se descargan o generan al construir; las de los servos son nuestras (CC0) pero también se generan al construir, para no guardar binarios; las del lab quedan en el servidor. `ensamble.yaml` y `piel/parametros.yaml` solo traen números.
- **Por revisar:** los ejes y rangos vienen del xacro de Artur (GPL-3.0) y las posiciones se midieron contra sus mallas (CC BY-NC 4.0). Se citan aquí; falta confirmar con RNF-09 bajo qué licencia queda `ensamble.yaml`. Publicar las STL de Vicente necesita su OK.

## Qué tan confiable es
| Confianza | Piezas | Error típico |
|---|---|---|
| alta | 48: mandíbula, labio, mejillas, cejas, frente, engranajes, soportes, cráneo y tapa superior, columna del cuello, 6 piezas de Vicente tal como vienen, los servos de mandíbula y frente, el adaptador del brazo del servo de giro y los 2 soportes de los servos de párpados | 0,1–0,6 mm |
| media | 57: ojos, párpados e iris, una ceja, cáscara trasera, placas y pistones del cuello, biela de la mandíbula, segundo EarLock, SkullServoFix, las copias simétricas de las piezas de Vicente, las 2 pupilas, la piel, los servos de ojos, párpados y giro, su adaptador, el soporte del PCA9685 y las bielas de ojos y párpados | 0,3–4 mm |
| baja | 6: el soporte del servo central del cuello y su tornillo (falta el CAD para ver hacia dónde mira el eje) y las 2 bielas verticales de los ojos con sus rótulas (~2 mm) | — |

- **Fuera del dibujo:** 8 de los 20 servos (cejas, labio y mejillas: sus piezas no traen un alojamiento con los agujeros de las orejas; los 3 del cuello van en la base de Vicente, falta su CAD), los brazos (horns) de los servos (las bielas suponen el agujero a 8 mm del eje), el tablero PCA9685 y el resto de la electrónica, `NeckBoltsV2`, `ThroatHoleV3` y la guía del pistón frontal: no hay de dónde sacar su posición sin inventarla.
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
- **Pistones:** son articulaciones prismáticas con `<mimic>`: suben o bajan por su tornillo 46 mm (el frontal) o 36 mm (los laterales) por radián de cabeceo o alabeo. `robot_state_publisher` las calcula y el puente también las publica.
- **Cuánto gira la pieza por grado de servo** (`relacion` en `ensamble.yaml`): cabeceo 0,37 y alabeo 0,36 rad por rad (por el paso de los tornillos helicoidales: 108 y 81 mm por vuelta). El giro es 1:1 por los engranajes, pero el servo es de **270°** (`carrera_grados: 270` en `config/servos.yaml`): un grado de mando son 1,5° reales.
- **Por medir en el robot:** con la cabeza a nivel, el pistón lateral queda casi al fondo de su tornillo; o la cabeza no queda a nivel con los servos a 90°, o la base real difiere del STL.

## Servos
Los servos no tienen STL oficial, así que los dibujamos nosotros con las cotas de la ficha (`servos/servodim.py`): cuerpo, orejas con sus agujeros, tapa del eje y estriado. Son mallas propias, licencia **CC0**. Van en la capa mecanismo, fijos a la cabeza (gris oscuro).

| Modelo | Cuántos se dibujan | Dónde | Cotas |
|---|---|---|---|
| JX PDI-1109MG (9 g) | 10 | 4 de los ojos (2 por ojo, bajo la base), 4 de los párpados (en el soporte lateral), 2 de la frente | 23,2 × 12,0 × 24,8 mm (ficha de JX); orejas y alto del cuerpo del SG90 (mismo formato); agujeros a 28,0 mm, medidos en las piezas |
| JX PDI-6221MG (20 kg·cm) | 2 | mandíbula (sobre SkullServoFixV5) y giro del cuello (en la nuca, sobre el ServoGear) | 40,5 × 20,2 × 38 mm (ficha); orejas del MG996R (mismo formato); agujeros 48,5 × 9,5 mm, medidos en SkullServoFixV5 |

- **El de giro del cuello** es «rojo, 20 kg·cm, 270°» según Vicente (17 dic 2026); la marca no está confirmada y se dibuja como el 6221MG, que tiene el mismo formato.
- **`servo:`** en cada servo de `ensamble.yaml` dice qué articulación mueve; `eje_salida_mm` y `eje_dir`, dónde queda la punta del eje. Son datos: `generar_urdf.py` no los usa.
- **Choques que quedan** (pose neutra, más de 1,4 mm de penetración): el servo del párpado inferior entra ~4 mm en `JawHingeV4` (la bisagra ya choca con `Eye-*-BaseV5` en la pose de Artur: es la posición relativa bisagra/base, no del servo), y el servo de giro solapa ~1,5 mm con su `servoAdapterV1` (el `SkullServoFixV5`, de confianza media, deja 2,5 mm donde el adaptador mide 3,8). Al mover ojos y párpados, las bielas giran con la pieza que empujan y no con el brazo del servo: pueden rozarse 1–2 mm.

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
4. **Agujeros:** los **ojos** se abren con una elipse delante de cada globo (centro = pivotes de los ojos en el ensamble; 14,8 × 9,2 mm de semiejes) y la **boca** con una elipse de 21 × 3,5 mm sobre la línea de los labios. La parte bajo la boca (`piel_mandibula.stl`) se mueve con la mandíbula, así que al abrirla la boca se abre.
5. Se simplifica a ~58 mil triángulos en total.

Para cambiar los agujeros, el corte o la resolución, edita `piel/parametros.yaml` y reconstruye. Para probarlo en tu computador (con [uv](https://docs.astral.sh/uv/)):
```bash
cd servidor/gemelo/ros/modelos/i2head
uv run --python 3.12 --with numpy==2.5.5 --with scipy==1.18.1 --with trimesh==5.2.5 --with scikit-image==0.26.0 \
  --with fast-simplification==0.2.0 --with pyyaml==6.0.2 \
  python piel/generar_piel.py /tmp/moldes ensamble.yaml piel/parametros.yaml /tmp/piel
```

## Cambiar algo
1. Edita `ensamble.yaml` (por ejemplo, un `signo` o un color) o `piel/parametros.yaml`.
2. En el servidor: `sudo docker compose up -d --build` (el ensamble se copia y la piel y los servos se generan al construir).
