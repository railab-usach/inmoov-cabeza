FROM python:3.12-slim
RUN pip install --no-cache-dir paho-mqtt==2.1.0 PyYAML==6.0.2
WORKDIR /opt/editor
COPY servidor.py index.html ./
EXPOSE 8081
CMD ["python", "-u", "servidor.py"]
