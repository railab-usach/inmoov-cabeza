#!/bin/bash
# Arranca el gemelo: URDF desde servos.yaml, robot_state_publisher, puente MQTT y foxglove_bridge.
set -eo pipefail
source /opt/ros/jazzy/setup.bash
export AMENT_PREFIX_PATH=/opt/modelos:$AMENT_PREFIX_PATH   # paquete inmoov_clasica con las mallas
python3 /app/herramientas/generar_urdf.py /app/config/servos.yaml > /tmp/cabeza.urdf
ros2 run robot_state_publisher robot_state_publisher \
  --ros-args -p robot_description:="$(cat /tmp/cabeza.urdf)" &
python3 /opt/gemelo/puente.py &
ros2 launch foxglove_bridge foxglove_bridge_launch.xml port:=8765 address:=0.0.0.0 &
wait -n   # si uno muere, el contenedor termina y Docker lo reinicia
exit 1
