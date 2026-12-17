# ROS 2 Jazzy (LTS hasta 2029) en contenedor: el sistema del servidor no importa.
FROM ros:jazzy-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-jazzy-robot-state-publisher ros-jazzy-foxglove-bridge \
      python3-paho-mqtt python3-yaml curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY modelos/inmoov_clasica/bajar.sh /opt/gemelo/bajar_clasica.sh
RUN bash /opt/gemelo/bajar_clasica.sh /opt/modelos   # mallas de la cabeza clásica (ver modelos/inmoov_clasica)
COPY arrancar.sh puente.py publicar_capa.py /opt/gemelo/
RUN chmod +x /opt/gemelo/arrancar.sh
CMD ["/opt/gemelo/arrancar.sh"]
