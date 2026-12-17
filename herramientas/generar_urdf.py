"""Genera el URDF del gemelo digital de la cara desde config/servos.yaml (ADR-0012).

Cada servo es una articulación de revolución con su rango. La geometría son cajas
y esferas aproximadas: sirve para ver poses y expresiones, no para medir.
Mientras un servo no esté calibrado (min, max o neutro en null), se usa 90 ± 45 grados.

Uso: uv run --with pyyaml herramientas/generar_urdf.py [servos.yaml] > inmoov_cabeza.urdf
"""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import yaml

# Dónde va cada servo: (padre, eje, origen xyz en m, forma, tamaño, color).
# Los ángulos del URDF son relativos al neutro: 0 rad = servo en su neutro.
# APROXIMACIÓN: el cuello real usa dos servos laterales (cuello_izq y cuello_der) que
# trabajan juntos; aquí cada uno inclina por su lado. El reto E1-6 lo corrige.
PIEZAS: dict[str, tuple[str, str, tuple[float, float, float], str, tuple[float, ...], str]] = {
    "cuello_giro":      ("base",       "0 0 1",  (0, 0, 0.05),        "caja",   (0.06, 0.06, 0.04), "gris"),
    "cuello_adelante":  ("cuello_giro", "0 1 0", (0, 0, 0.04),        "caja",   (0.05, 0.05, 0.04), "gris"),
    "cuello_izq":       ("cuello_adelante", "1 0 0", (0, 0, 0.04),    "caja",   (0.04, 0.04, 0.02), "gris"),
    "cuello_der":       ("cuello_izq", "1 0 0", (0, 0, 0.02),         "caja",   (0.16, 0.15, 0.20), "piel"),
    "mandibula":        ("cuello_der", "0 1 0",  (0.0, 0, -0.11),     "caja",   (0.085, 0.10, 0.02), "piel"),
    "labio_superior":   ("cuello_der", "0 1 0",  (0.085, 0, -0.04),   "caja",   (0.01, 0.05, 0.008), "labio"),
    "mejilla_der":      ("cuello_der", "1 0 0",  (0.085, -0.05, -0.02), "caja", (0.012, 0.03, 0.03), "mejilla"),
    "mejilla_izq":      ("cuello_der", "1 0 0",  (0.085, 0.05, -0.02),  "caja", (0.012, 0.03, 0.03), "mejilla"),
    "ojo_der_lateral":  ("cuello_der", "0 0 1",  (0.08, -0.03, 0.03),  "nada",  (), ""),
    "ojo_der_vertical": ("ojo_der_lateral", "0 1 0", (0, 0, 0),        "esfera", (0.012,), "ojo"),
    "ojo_izq_lateral":  ("cuello_der", "0 0 1",  (0.08, 0.03, 0.03),   "nada",  (), ""),
    "ojo_izq_vertical": ("ojo_izq_lateral", "0 1 0", (0, 0, 0),        "esfera", (0.012,), "ojo"),
    "parpado_der_sup":  ("cuello_der", "0 1 0",  (0.08, -0.03, 0.03),  "caja",  (0.005, 0.03, 0.012), "piel"),
    "parpado_der_inf":  ("cuello_der", "0 1 0",  (0.08, -0.03, 0.03),  "caja",  (0.005, 0.03, 0.008), "piel"),
    "parpado_izq_sup":  ("cuello_der", "0 1 0",  (0.08, 0.03, 0.03),   "caja",  (0.005, 0.03, 0.012), "piel"),
    "parpado_izq_inf":  ("cuello_der", "0 1 0",  (0.08, 0.03, 0.03),   "caja",  (0.005, 0.03, 0.008), "piel"),
    "ceja_der":         ("cuello_der", "1 0 0",  (0.085, -0.03, 0.055), "caja", (0.005, 0.035, 0.006), "ceja"),
    "ceja_izq":         ("cuello_der", "1 0 0",  (0.085, 0.03, 0.055),  "caja", (0.005, 0.035, 0.006), "ceja"),
    "frente_der":       ("cuello_der", "0 1 0",  (0.08, -0.035, 0.08), "caja",  (0.005, 0.04, 0.02), "piel"),
    "frente_izq":       ("cuello_der", "0 1 0",  (0.08, 0.035, 0.08),  "caja",  (0.005, 0.04, 0.02), "piel"),
}
# Corrimiento del dibujo respecto del eje de giro: la mandíbula gira desde su borde de atrás.
CORRIMIENTO = {"mandibula": (0.0425, 0, 0)}

COLORES = {"gris": "0.5 0.5 0.5 1", "piel": "0.93 0.82 0.72 1", "mejilla": "0.95 0.72 0.66 1", "labio": "0.75 0.4 0.4 1",
           "ojo": "0.95 0.95 0.95 1", "ceja": "0.2 0.15 0.1 1"}


def forma_xml(forma: str, tam: tuple[float, ...], color: str, corr=(0, 0, 0)) -> str:
    if forma == "nada":
        return ""
    geom = (f'<box size="{tam[0]} {tam[1]} {tam[2]}"/>' if forma == "caja"
            else f'<sphere radius="{tam[0]}"/>')
    return (f'<visual><origin xyz="{corr[0]} {corr[1]} {corr[2]}"/><geometry>{geom}</geometry>'
            f'<material name="{color}"><color rgba="{COLORES[color]}"/></material></visual>')


def generar(servos: dict) -> str:
    faltan = set(PIEZAS) ^ set(servos)
    if faltan:
        raise SystemExit(f"servos.yaml y PIEZAS no calzan: {sorted(faltan)}")
    partes = ['<?xml version="1.0"?>', '<robot name="inmoov_cabeza">', '<link name="base"/>']
    for nombre, (padre, eje, xyz, forma, tam, color) in PIEZAS.items():
        s = servos[nombre]
        neutro = s.get("neutro") if s.get("neutro") is not None else 90
        lo = s.get("min") if s.get("min") is not None else neutro - 45
        hi = s.get("max") if s.get("max") is not None else neutro + 45
        vel = math.radians(s.get("vel_max_gps") or 60)
        partes.append(f'<link name="{escape(nombre)}">{forma_xml(forma, tam, color, CORRIMIENTO.get(nombre, (0, 0, 0)))}</link>')
        partes.append(
            f'<joint name="{escape(nombre)}" type="revolute">'
            f'<parent link="{padre}"/><child link="{escape(nombre)}"/>'
            f'<origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}" rpy="0 0 0"/><axis xyz="{eje}"/>'
            f'<limit lower="{math.radians(lo - neutro):.4f}" upper="{math.radians(hi - neutro):.4f}"'
            f' effort="1" velocity="{vel:.3f}"/></joint>'
        )
    partes.append("</robot>")
    return "\n".join(partes) + "\n"


if __name__ == "__main__":
    ruta = Path(sys.argv[1] if len(sys.argv) > 1 else "config/servos.yaml")
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    sys.stdout.write(generar(datos["servos"]))
