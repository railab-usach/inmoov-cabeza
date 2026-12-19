# Etapa «piel»: genera la piel de silicona de la i2Head desde los moldes oficiales, las mallas de los servos y la
# tornillería (ver modelos/i2head/README.md).
# Las STL de la piel salen de moldes CC BY-NC, así que no van a git: se hacen aquí (~10 s, ~1,5 GB de RAM); las de
# los servos se generan aquí para no subir binarios. Solo se copian las STL a la imagen final.
# Versiones fijadas, solo ruedas binarias (nada se compila).
FROM python:3.12-slim AS piel
RUN pip install --no-cache-dir --only-binary=:all: numpy==2.5.5 scipy==1.18.1 trimesh==5.2.5 \
      scikit-image==0.26.0 fast-simplification==0.2.0 pyyaml==6.0.2
# Servos y sus brazos: mallas propias (CC0) desde las cotas de su ficha (modelos/i2head/servos); manifold3d hace las
# uniones (rueda manylinux_2_28 x86_64 para cp312).
RUN pip install --no-cache-dir --only-binary=:all: manifold3d==4.0.0
COPY modelos/i2head/servos/modelo_servo.py modelos/i2head/servos/servodim.py /opt/servos/
RUN python3 /opt/servos/modelo_servo.py /opt/piel/salida
# Tornillería (capa «tornilleria»): una STL propia (CC0) por cada norma × métrica × largo que piden los subensambles,
# dibujada desde las cotas de las normas (modelos/i2head/tornilleria). Determinista: mismas STL en cada construcción.
COPY modelos/i2head/tornilleria/ /opt/tornilleria/
COPY modelos/i2head/ensamble/ /opt/tornilleria/ensamble/
RUN python3 /opt/tornilleria/tornilleria.py /opt/tornilleria/ensamble/*.yaml -o /opt/piel/salida
COPY modelos/i2head/piel/generar_piel.py modelos/i2head/piel/parametros.yaml modelos/i2head/ensamble.yaml /opt/piel/
RUN python3 /opt/piel/generar_piel.py /opt/piel/moldes /opt/piel/ensamble.yaml /opt/piel/parametros.yaml /opt/piel/salida

# ROS 2 Jazzy (LTS hasta 2029) en contenedor: el sistema del servidor no importa.
FROM ros:jazzy-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-jazzy-robot-state-publisher ros-jazzy-foxglove-bridge \
      python3-paho-mqtt python3-yaml curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY modelos/inmoov_clasica/bajar.sh /opt/gemelo/bajar_clasica.sh
RUN bash /opt/gemelo/bajar_clasica.sh /opt/modelos   # mallas de la cabeza clásica (ver modelos/inmoov_clasica)
COPY modelos/i2head/bajar.sh modelos/i2head/separar.py modelos/i2head/ensamble.yaml /opt/gemelo/i2head/
COPY modelos/i2head/ensamble/ /opt/gemelo/i2head/ensamble/
RUN bash /opt/gemelo/i2head/bajar.sh /opt/modelos     # mecanismo y cuello de la i2Head (ver modelos/i2head)
COPY --from=piel /opt/piel/salida/ /opt/modelos/share/inmoov_i2head/meshes/
COPY arrancar.sh puente.py publicar_capa.py /opt/gemelo/
RUN chmod +x /opt/gemelo/arrancar.sh
CMD ["/opt/gemelo/arrancar.sh"]
