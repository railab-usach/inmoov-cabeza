#!/bin/bash
# Baja las mallas de la i2Head (no van en git: licencia CC BY-NC del diseño InMoov) y corta las STL
# que traen varias piezas juntas. Se corre al construir el contenedor ros.
# Destino: paquete ROS "inmoov_i2head" en $1 (por defecto /opt/modelos), con ensamble.yaml al lado.
# La piel (piel_cara.stl, piel_mandibula.stl), los servos y sus brazos (servo_*.stl, brazo_*.stl) y la tornillería
# (tornillo_*.stl, tuerca_*.stl, arandela_*.stl), mallas propias, los hace otra etapa del Dockerfile
# (piel/generar_piel.py, servos/modelo_servo.py y tornilleria/tornilleria.py).
set -euo pipefail
PREFIJO="${1:-/opt/modelos}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
DEST="$PREFIJO/share/inmoov_i2head"
mkdir -p "$DEST/meshes" "$PREFIJO/share/ament_index/resource_index/packages"

# 1. STL oficiales de inmoov.fr (Gaël Langevin). Sin -A el servidor responde 403 a curl.
OFICIAL="https://inmoov.fr/wp-content/uploads/stl"
I2HEAD="BottomTeethV1 CheekPullerV3 EarLockV1 EyebrowSupportV3 EyebrowV3 FaceHolderLeftV5 FaceHolderRightV5
  ForHeadSupportV2 ForHeadsV4 GearHolderV3 JawHingeV4 JawSupportV2 JawV5 LowBackV5 MainGearV2 RingV2
  SkullServoFixV5 TeethTopHolderV3 TopBackskullV4 TopTeethV3 TopskullFrontV1 UpperLipV2
  TopskullV5 ServoGearV2 JawPistonV1NoSupport servoAdapterV1 servoHornAdapterV1 PCA9685ConnectV2 PCA9685supportV1"
I2EYES="Eye-L-AllPartsV2 Eye-L-BaseV5 Eye-R-AllPartsV2 Eye-R-BaseV5"
NECK="NeckPlateHighV2 NeckPlateV2 NeckV3 NeckJointLowerV5 NeckPistonSideV1 NeckPistonV2
  NeckPistonFrontV2 NeckPistonBaseFrontV1"
baja() {  # carpeta pieza
  curl -fsSL --retry 3 -A "Mozilla/5.0" -o "$DEST/meshes/$2.stl" "$OFICIAL/$1/$2.stl"
}
for p in $I2HEAD; do baja i2Head "$p"; done
for p in $I2EYES; do baja i2Eyes "$p"; done
for p in $NECK; do baja Neck "$p"; done

# 2. Piezas sin equivalente oficial en el ensamble: pupilas-cámara del modelo de Artur Fedjukevits
#    (github.com/Artur-Fedjukevits/inmoov_ros2, mallas CC BY-NC 4.0), commit fijado para que no cambie solo.
COMMIT=73c584b5f0d9a7604c13224bdade3d6c52756776
ARTUR="https://raw.githubusercontent.com/Artur-Fedjukevits/inmoov_ros2/$COMMIT/src/inmoov_description/meshes"
for m in i02_head_right_eye_vertical_visual_2 i02_head_left_eye_vertical_visual_2; do
  curl -fsSL --retry 3 -o "$DEST/meshes/$m.obj" "$ARTUR/$m.obj"
done

# 3. Cortar las STL con varias piezas (Pieza-c0.stl, Pieza-c1.stl, ...) y dejar el ensamble junto a las mallas.
python3 "$AQUI/separar.py" "$DEST/meshes" "$AQUI/ensamble.yaml"
cp "$AQUI/ensamble.yaml" "$DEST/ensamble.yaml"
rm -rf "$DEST/ensamble" && cp -r "$AQUI/ensamble" "$DEST/ensamble"   # subensambles (piezas y tornillos)
touch "$PREFIJO/share/ament_index/resource_index/packages/inmoov_i2head"   # así ROS encuentra package://inmoov_i2head

# 4. Piezas del lab (base del cuello de Vicente): no se bajan de internet. compose monta la carpeta del servidor
#    GEMELO_PIEZAS_LAB en $PREFIJO/lab; el paquete inmoov_lab apunta ahí (package://inmoov_lab/meshes/...).
mkdir -p "$PREFIJO/lab" "$PREFIJO/share/inmoov_lab"
ln -sfn "$PREFIJO/lab" "$PREFIJO/share/inmoov_lab/meshes"
touch "$PREFIJO/share/ament_index/resource_index/packages/inmoov_lab"
echo "i2Head: $(ls "$DEST/meshes" | wc -l) mallas en $DEST/meshes"
