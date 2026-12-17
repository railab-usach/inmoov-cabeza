"""Editor web de expresiones del gemelo (ADR-0012). Solo biblioteca estándar + paho + pyyaml.

GET  /                  la página
GET  /api/servos        los 20 servos con min, max y neutro (de config/servos.yaml)
POST /api/pose          {"grados": {...}} → se publica en MQTT inmoov/servos/pose
GET  /api/expresiones   config/expresiones.yaml como JSON
POST /api/expresiones   {"nombre": "contento", "grados": {...}} → se guarda en el YAML
"""
import json
import logging
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import paho.mqtt.client as mqtt
import yaml

CONFIG = Path(os.environ.get("CONFIG_DIR", "/app/config"))
EXPRESIONES = CONFIG / "expresiones.yaml"
PAGINA = Path(__file__).with_name("index.html")
NOMBRE_OK = re.compile(r"^[a-z0-9_]{1,30}$")
log = logging.getLogger("editor")
candado = threading.Lock()

cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
cliente.connect_async(os.environ.get("MQTT_HOST", "mqtt"), int(os.environ.get("MQTT_PUERTO", "1883")))
cliente.loop_start()


def servos() -> list[dict]:
    datos = yaml.safe_load((CONFIG / "servos.yaml").read_text(encoding="utf-8"))["servos"]
    salida = []
    for nombre, s in datos.items():
        neutro = s.get("neutro") if s.get("neutro") is not None else 90
        salida.append({
            "nombre": nombre,
            "neutro": neutro,
            "min": s.get("min") if s.get("min") is not None else neutro - 45,
            "max": s.get("max") if s.get("max") is not None else neutro + 45,
            "calibrado": all(s.get(k) is not None for k in ("min", "max", "neutro")),
        })
    return salida


def leer_expresiones() -> dict:
    if not EXPRESIONES.exists():
        return {}
    return (yaml.safe_load(EXPRESIONES.read_text(encoding="utf-8")) or {}).get("expresiones", {})


class Manejador(BaseHTTPRequestHandler):
    def responder(self, codigo: int, cuerpo: bytes, tipo: str = "application/json") -> None:
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def json(self, codigo: int, datos) -> None:
        self.responder(codigo, json.dumps(datos, ensure_ascii=False).encode())

    def leer(self) -> dict:
        largo = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(min(largo, 65536)) or b"{}")

    def do_GET(self) -> None:
        if self.path == "/":
            html = PAGINA.read_text(encoding="utf-8")
            html = html.replace("__VISOR_PUERTO__", os.environ.get("VISOR_PUERTO", "8080"))
            html = html.replace("__PUENTE_PUERTO__", os.environ.get("PUENTE_PUERTO", "8765"))
            self.responder(200, html.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/servos":
            self.json(200, servos())
        elif self.path == "/api/expresiones":
            self.json(200, leer_expresiones())
        else:
            self.json(404, {"error": "no existe"})

    def do_POST(self) -> None:
        try:
            datos = self.leer()
            validos = {s["nombre"]: s for s in servos()}
            grados = {n: float(g) for n, g in datos.get("grados", {}).items() if n in validos}
        except (ValueError, TypeError) as e:
            self.json(400, {"error": str(e)})
            return
        for n, g in grados.items():  # nunca fuera de los límites de servos.yaml
            grados[n] = max(validos[n]["min"], min(validos[n]["max"], g))
        if self.path == "/api/pose":
            msg = {"v": 1, "t": int(time.time() * 1000), "grados": grados}
            cliente.publish("inmoov/servos/pose", json.dumps(msg), qos=0)
            self.json(200, {"ok": True})
        elif self.path == "/api/expresiones":
            nombre = str(datos.get("nombre", ""))
            if not NOMBRE_OK.match(nombre):
                self.json(400, {"error": "nombre: minúsculas, números o _ (máx. 30)"})
                return
            with candado:
                todas = leer_expresiones()
                todas[nombre] = {"grados": grados, "autor": str(datos.get("autor", ""))[:40]}
                texto = "# Expresiones guardadas desde el editor del gemelo (ADR-0012, reto E1-5).\n"
                texto += yaml.safe_dump({"version": 1, "expresiones": todas}, allow_unicode=True, sort_keys=True)
                EXPRESIONES.write_text(texto, encoding="utf-8")
            log.info("expresión guardada: %s", nombre)
            self.json(200, {"ok": True})
        else:
            self.json(404, {"error": "no existe"})

    def log_message(self, formato, *args) -> None:
        log.debug(formato, *args)


if __name__ == "__main__":
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    ThreadingHTTPServer(("0.0.0.0", 8081), Manejador).serve_forever()
