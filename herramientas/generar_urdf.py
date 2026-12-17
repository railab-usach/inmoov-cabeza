"""Genera el URDF del gemelo digital de la cara desde config/servos.yaml (ADR-0012).

Cada servo es una articulación de revolución con su rango. La geometría son cajas
y esferas aproximadas: sirve para ver poses y expresiones, no para medir.
Mientras un servo no esté calibrado (min, max o neutro en null), se usa 90 ± 45 grados.

Hay dos modelos (variable GEMELO_MODELO):
- clasica (por defecto): mallas de la cabeza InMoov clásica (servidor/gemelo/ros/modelos/inmoov_clasica)
  para cráneo, cara, mandíbula y ojos; cejas, párpados, mejillas, labio y frente siguen como cajas.
  PROVISIONAL: el lab armó la i2Head, que no tiene un ensamble publicado (reto E1-6).
- cajas: solo cajas y esferas, sin descargar nada.

Dos capas (opción --capa), como la cabeza real: piezas impresas movidas por servos bajo una piel de silicona.
- mecanismo: todo lo que no es piel (cuello, soportes, ojos, cajas de cejas, párpados, mejillas, labio y frente).
- piel: lo que recubre (clasica: cráneo, cara, orejas y mandíbula; cajas: la caja de la cabeza y la mandíbula).
- todo (por defecto): las dos juntas, como antes.
Las dos capas tienen los mismos eslabones y articulaciones: el visor dibuja la piel sobre los mismos marcos /tf
que publica el único robot_state_publisher (el de la capa mecanismo), así que no hay TF duplicados.

Uso: GEMELO_MODELO=cajas uv run --with pyyaml herramientas/generar_urdf.py [servos.yaml] [--capa piel] > inmoov_cabeza.urdf
"""
import argparse
import math
import os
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

# Modelo clásico: la cabeza InMoov va en el eslabón cuello_der, corrida H para quedar sobre el cuello.
# Posiciones tomadas del URDF de AlansRobotLab/inmoov_ros (inmoov_description), en m; la cara del
# original iba corrida 0,0637 m en Y por error y aquí va en X (hacia adelante), como cierra la malla.
H = (-0.05, 0.0, -0.02)
FIJAS_CLASICA = [  # (malla, xyz respecto del marco de la cabeza clásica, color)
    ("head_base", (0, 0, 0), "gris"), ("head", (0, 0, 0.0245), "gris"), ("skull", (0.044, 0, 0), "piel"),
    ("earleftv1", (0.035, 0.056, 0.0682), "piel"), ("earrightv1", (0.035, -0.056, 0.0682), "piel"),
    ("face", (0.1077, 0, 0.079), "piel"), ("eyesupport", (0.1077, 0, 0.079), "gris"),
]
# Servos que cambian de lugar o de forma en el modelo clásico: (xyz del eje respecto de la cabeza
# clásica, visuales [(malla o caja, tamaño, corrimiento, color)]).
OJO = [("eye", None, (0.003, 0, 0), "ojo"), ("iris", None, (0.0061, 0, 0), "ceja")]
CLASICA = {
    "mandibula":        ((0.0375, 0.0005, 0.0682), [("jaw", None, (0, 0, 0), "piel")]),
    "ojo_der_lateral":  ((0.1077, -0.033, 0.0754), [("l_eyesupport", None, (0, 0, 0), "gris")]),
    "ojo_izq_lateral":  ((0.1077, 0.033, 0.0754), [("r_eyesupport", None, (0, 0, 0), "gris")]),
    "ojo_der_vertical": ((0, 0, 0), OJO),
    "ojo_izq_vertical": ((0, 0, 0), OJO),
    "parpado_der_sup":  ((0.12, -0.033, 0.0754), [("caja", (0.006, 0.038, 0.01), (0, 0, 0.016), "piel")]),
    "parpado_der_inf":  ((0.12, -0.033, 0.0754), [("caja", (0.006, 0.038, 0.008), (0, 0, -0.016), "piel")]),
    "parpado_izq_sup":  ((0.12, 0.033, 0.0754), [("caja", (0.006, 0.038, 0.01), (0, 0, 0.016), "piel")]),
    "parpado_izq_inf":  ((0.12, 0.033, 0.0754), [("caja", (0.006, 0.038, 0.008), (0, 0, -0.016), "piel")]),
    "ceja_der":         ((0.14, -0.033, 0.104), [("caja", (0.006, 0.04, 0.007), (0, 0, 0), "ceja")]),
    "ceja_izq":         ((0.14, 0.033, 0.104), [("caja", (0.006, 0.04, 0.007), (0, 0, 0), "ceja")]),
    "frente_der":       ((0.14, -0.035, 0.125), [("caja", (0.006, 0.045, 0.02), (0, 0, 0), "piel")]),
    "frente_izq":       ((0.14, 0.035, 0.125), [("caja", (0.006, 0.045, 0.02), (0, 0, 0), "piel")]),
    "mejilla_der":      ((0.145, -0.05, 0.045), [("caja", (0.012, 0.025, 0.03), (0, 0, 0), "mejilla")]),
    "mejilla_izq":      ((0.145, 0.05, 0.045), [("caja", (0.012, 0.025, 0.03), (0, 0, 0), "mejilla")]),
    "labio_superior":   ((0.155, 0, 0.033), [("caja", (0.01, 0.05, 0.008), (0, 0, 0), "labio")]),
}
MALLAS = "package://inmoov_clasica/meshes"
# Lichtblick lee las STL con Y hacia arriba (ajuste «Mesh up axis», por defecto Y-up) y las gira +90° en X.
# Este giro lo deshace, para que la cabeza salga derecha sin tocar el visor. En RViz u otro visor Z-up,
# poner GIRO_MALLA = "0 0 0".
GIRO_MALLA = "-1.5708 0 0"

# Qué va en la capa piel (el resto es mecanismo). Clasica: nombres de malla; cajas: servos cuya caja es piel.
PIEL_CLASICA = {"skull", "earleftv1", "earrightv1", "face", "jaw"}
PIEL_CAJAS = {"cuello_der", "mandibula"}
CAPAS = ("todo", "mecanismo", "piel")

COLORES = {"gris": "0.5 0.5 0.5 1", "piel": "0.93 0.82 0.72 1", "mejilla": "0.95 0.72 0.66 1", "labio": "0.75 0.4 0.4 1",
           "ojo": "0.95 0.95 0.95 1", "ceja": "0.2 0.15 0.1 1"}


def forma_xml(forma: str, tam, color: str, corr=(0, 0, 0)) -> str:
    if forma == "nada":
        return ""
    if forma == "caja":
        geom = f'<box size="{tam[0]} {tam[1]} {tam[2]}"/>'
    elif forma == "esfera":
        geom = f'<sphere radius="{tam[0]}"/>'
    else:  # malla STL en mm
        geom = f'<mesh filename="{MALLAS}/{forma}.stl" scale="0.001 0.001 0.001"/>'
    rpy = GIRO_MALLA if forma not in ("caja", "esfera") else "0 0 0"
    corr = tuple(round(c, 5) for c in corr)
    return (f'<visual><origin xyz="{corr[0]} {corr[1]} {corr[2]}" rpy="{rpy}"/><geometry>{geom}</geometry>'
            f'<material name="{color}"><color rgba="{COLORES[color]}"/></material></visual>')


def mas(a, b):
    return tuple(x + y for x, y in zip(a, b))


def generar(servos: dict, modelo: str = "clasica", capa: str = "todo") -> str:
    if modelo not in ("clasica", "cajas"):
        raise SystemExit(f"GEMELO_MODELO debe ser clasica o cajas, no {modelo!r}")
    if capa not in CAPAS:
        raise SystemExit(f"--capa debe ser una de {CAPAS}, no {capa!r}")
    faltan = set(PIEZAS) ^ set(servos)
    if faltan:
        raise SystemExit(f"servos.yaml y PIEZAS no calzan: {sorted(faltan)}")
    robot = "inmoov_cabeza" if capa == "todo" else f"inmoov_cabeza_{capa}"
    partes = ['<?xml version="1.0"?>', f'<robot name="{robot}">', '<link name="base"/>']
    for nombre, (padre, eje, xyz, forma, tam, color) in PIEZAS.items():
        s = servos[nombre]
        neutro = s.get("neutro") if s.get("neutro") is not None else 90
        lo = s.get("min") if s.get("min") is not None else neutro - 45
        hi = s.get("max") if s.get("max") is not None else neutro + 45
        vel = math.radians(s.get("vel_max_gps") or 60)
        # visuales: (forma, tamaño, color, corrimiento, ¿es piel?)
        visuales = [(forma, tam, color, CORRIMIENTO.get(nombre, (0, 0, 0)), nombre in PIEL_CAJAS)]
        if modelo == "clasica" and nombre == "cuello_der":  # la cabeza clásica reemplaza la caja
            visuales = [(m, None, c, mas(H, o), m in PIEL_CLASICA) for m, o, c in FIJAS_CLASICA]
        elif modelo == "clasica" and nombre in CLASICA:
            pos, piezas = CLASICA[nombre]
            xyz = pos if padre != "cuello_der" else mas(H, pos)
            visuales = [(f, t, c, o, f in PIEL_CLASICA) for f, t, o, c in piezas]
        visual = "".join(forma_xml(f, t, c, o) for f, t, c, o, es_piel in visuales
                         if capa == "todo" or es_piel == (capa == "piel"))
        xyz = tuple(round(v, 5) for v in xyz)
        rpy = "0 0.09 0" if modelo == "clasica" and nombre == "mandibula" else "0 0 0"
        partes.append(f'<link name="{escape(nombre)}">{visual}</link>')
        partes.append(
            f'<joint name="{escape(nombre)}" type="revolute">'
            f'<parent link="{padre}"/><child link="{escape(nombre)}"/>'
            f'<origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}" rpy="{rpy}"/><axis xyz="{eje}"/>'
            f'<limit lower="{math.radians(lo - neutro):.4f}" upper="{math.radians(hi - neutro):.4f}"'
            f' effort="1" velocity="{vel:.3f}"/></joint>'
        )
    partes.append("</robot>")
    return "\n".join(partes) + "\n"


if __name__ == "__main__":
    args = argparse.ArgumentParser(description="URDF del gemelo de la cara desde servos.yaml")
    args.add_argument("servos", nargs="?", default="config/servos.yaml", type=Path)
    args.add_argument("--capa", choices=CAPAS, default="todo", help="mecanismo, piel o todo (por defecto)")
    a = args.parse_args()
    datos = yaml.safe_load(a.servos.read_text(encoding="utf-8"))
    sys.stdout.write(generar(datos["servos"], os.environ.get("GEMELO_MODELO", "clasica"), a.capa))
