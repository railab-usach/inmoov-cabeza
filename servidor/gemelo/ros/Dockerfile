# ROS 2 Jazzy (LTS hasta 2029) en contenedor: el sistema del servidor no importa.
FROM ros:jazzy-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends \
      ros-jazzy-robot-state-publisher ros-jazzy-foxglove-bridge \
      python3-paho-mqtt python3-yaml \
    && rm -rf /var/lib/apt/lists/*
COPY arrancar.sh puente.py /opt/gemelo/
RUN chmod +x /opt/gemelo/arrancar.sh
CMD ["/opt/gemelo/arrancar.sh"]
