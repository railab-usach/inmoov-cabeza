#!/bin/bash
# Arranca el gemelo: URDF desde servos.yaml, robot_state_publisher, puente MQTT y foxglove_bridge.
# Tres capas que el visor prende y apaga por separado (ver herramientas/generar_urdf.py):
#   /robot_description        mecanismo (piezas impresas, ojos, soportes, cuello); robot_state_publisher publica /tf
#   /piel_description         piel de silicona, con los mismos eslabones: se dibuja sobre esos mismos /tf
#   /tornilleria_description  tornillos, tuercas y arandelas, también sobre esos /tf
set -eo pipefail
source /opt/ros/jazzy/setup.bash
export AMENT_PREFIX_PATH=/opt/modelos:$AMENT_PREFIX_PATH   # paquetes inmoov_i2head e inmoov_clasica con las mallas
# --factores: relación servo → pieza que usa el puente con GEMELO_MODELO=i2head (en los otros, {})
python3 /app/herramientas/generar_urdf.py /app/config/servos.yaml --capa mecanismo --factores /tmp/factores.json > /tmp/mecanismo.urdf
python3 /app/herramientas/generar_urdf.py /app/config/servos.yaml --capa piel > /tmp/piel.urdf
python3 /app/herramientas/generar_urdf.py /app/config/servos.yaml --capa tornilleria > /tmp/tornilleria.urdf
ros2 run robot_state_publisher robot_state_publisher \
  --ros-args -p robot_description:="$(cat /tmp/mecanismo.urdf)" &
python3 /opt/gemelo/publicar_capa.py /piel_description /tmp/piel.urdf &   # sin /tf propio: no duplica marcos
python3 /opt/gemelo/publicar_capa.py /tornilleria_description /tmp/tornilleria.urdf &
python3 /opt/gemelo/puente.py &
ros2 launch foxglove_bridge foxglove_bridge_launch.xml port:=8765 address:=0.0.0.0 &
wait -n   # si uno muere, el contenedor termina y Docker lo reinicia
exit 1
