"""Puente MQTT → ROS 2 del gemelo digital (ADR-0012).

Escucha `inmoov/servos/pose` ({"v":1,"t":...,"grados":{"mandibula":95,...}}) y publica
/joint_states a 25 Hz con la última pose conocida. Los ángulos van relativos al neutro de
cada servo, igual que en herramientas/generar_urdf.py. Sin mensajes, la cara queda en neutro.
"""
import json
import logging
import math
import os
import threading

import paho.mqtt.client as mqtt
import rclpy
import yaml
from rclpy.node import Node
from sensor_msgs.msg import JointState

TEMA = "inmoov/servos/pose"
log = logging.getLogger("puente")


def leer_factores(ruta: str) -> dict:
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def a_pieza(grados: float, neutro: float, f: dict | None) -> float:
    """Ángulo del servo (grados) → ángulo de la articulación del URDF (rad)."""
    if not f:
        return math.radians(grados - neutro)
    d = grados - f["neutro"]
    tramo = (f["max"] - f["neutro"]) if d >= 0 else (f["neutro"] - f["min"])
    frac = max(-1.0, min(1.0, d / tramo if tramo else 0.0)) * f["signo"]
    return frac * f["sup"] if frac >= 0 else -frac * f["inf"]


class Puente(Node):
    def __init__(self) -> None:
        super().__init__("puente_mqtt")
        with open("/app/config/servos.yaml", encoding="utf-8") as f:
            servos = yaml.safe_load(f)["servos"]
        self.neutro = {n: (s.get("neutro") if s.get("neutro") is not None else 90) for n, s in servos.items()}
        self.factores = leer_factores(os.environ.get("GEMELO_FACTORES", "/tmp/factores.json"))
        self.grados = dict(self.neutro)
        self.lock = threading.Lock()
        self.pub = self.create_publisher(JointState, "/joint_states", 10)
        self.create_timer(0.04, self.publicar)

    def recibir(self, _c, _u, msg) -> None:
        try:
            datos = json.loads(msg.payload)
            nuevos = {n: float(g) for n, g in datos["grados"].items() if n in self.neutro}
        except (ValueError, KeyError, TypeError) as e:
            log.warning("mensaje inválido en %s: %s", TEMA, e)
            return
        with self.lock:
            self.grados.update(nuevos)

    def publicar(self) -> None:
        m = JointState()
        m.header.stamp = self.get_clock().now().to_msg()
        with self.lock:
            m.name = list(self.grados)
            m.position = [a_pieza(self.grados[n], self.neutro[n], self.factores.get(n)) for n in m.name]
        self.pub.publish(m)


def main() -> None:
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    rclpy.init()
    nodo = Puente()
    try:
        cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    except AttributeError:  # paho-mqtt 1.x (el de Ubuntu 24.04)
        cliente = mqtt.Client()
    cliente.on_message = nodo.recibir
    cliente.on_connect = lambda c, *_: c.subscribe(TEMA, qos=0)
    cliente.connect_async(os.environ.get("MQTT_HOST", "mqtt"), int(os.environ.get("MQTT_PORT", "1883")))
    cliente.loop_start()  # reintenta solo si el broker no está
    rclpy.spin(nodo)


if __name__ == "__main__":
    main()
