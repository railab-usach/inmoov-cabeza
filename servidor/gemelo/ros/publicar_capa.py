"""Publica una capa extra del gemelo (un URDF en texto) en un tema, guardado como /robot_description.

Uso: python3 publicar_capa.py /piel_description /tmp/piel.urdf   (igual con /tornilleria_description)

Va con durabilidad transient_local (la misma de robot_state_publisher): quien se conecte después,
como foxglove_bridge o el visor, recibe el último mensaje. No publica /tf: la capa usa los mismos
eslabones que /robot_description y el visor la dibuja sobre los marcos que ya existen.
"""
import sys

import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String


def main() -> None:
    tema, ruta = sys.argv[1], sys.argv[2]
    with open(ruta, encoding="utf-8") as f:
        urdf = f.read()
    rclpy.init()
    nodo = Node("capa_" + tema.strip("/").replace("/", "_"))
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
    nodo.create_publisher(String, tema, qos).publish(String(data=urdf))
    nodo.get_logger().info(f"{tema}: {len(urdf)} bytes desde {ruta}")
    rclpy.spin(nodo)


if __name__ == "__main__":
    main()
