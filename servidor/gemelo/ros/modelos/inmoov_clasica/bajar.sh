#!/bin/bash
# Baja las mallas de la cabeza InMoov clásica (no van en git: licencia CC BY-NC del diseño InMoov).
# Se corre al construir el contenedor ros. Destino: paquete ROS "inmoov_clasica" en $1 (por defecto /opt/modelos).
set -euo pipefail
PREFIJO="${1:-/opt/modelos}"
COMMIT=f2ff0082071dc9efa58f649b9491a0c03822ad46   # AlansRobotLab/inmoov_ros, fijado para que no cambie solo
URL="https://raw.githubusercontent.com/AlansRobotLab/inmoov_ros/$COMMIT/inmoov_meshes/meshes"
mkdir -p "$PREFIJO/share/inmoov_clasica/meshes" "$PREFIJO/share/ament_index/resource_index/packages"
for m in head_base head skull jaw face eyesupport l_eyesupport r_eyesupport eye iris earleftv1 earrightv1; do
  curl -fsSL --retry 3 -o "$PREFIJO/share/inmoov_clasica/meshes/$m.stl" "$URL/$m.stl"
done
touch "$PREFIJO/share/ament_index/resource_index/packages/inmoov_clasica"   # así ROS encuentra package://inmoov_clasica
echo "12 mallas en $PREFIJO/share/inmoov_clasica/meshes"
