"""Genera el URDF del gemelo digital de la cara desde config/servos.yaml (ADR-0012).

Cada servo es una articulación de revolución con su rango. La geometría son cajas
y esferas aproximadas: sirve para ver poses y expresiones, no para medir.
Mientras un servo no esté calibrado (min, max o neutro en null), se usa 90 ± 45 grados.

Hay tres modelos (variable GEMELO_MODELO):
- i2head (por defecto): el mecanismo impreso de la i2Head, la cabeza que armó el lab (servidor/gemelo/ros/modelos/i2head):
  STL oficiales de inmoov.fr ubicadas con el ensamble de Artur Fedjukevits, movidas por nuestros 16 servos
  de la cara, sobre el cuello real (piezas oficiales + base de Vicente, movido por los 4 servos del cuello)
  y bajo la piel de silicona sacada de los moldes, con su tornillería. Las piezas van en subensambles
  (cuello, cráneo, boca y cara, ojos: modelos/i2head/ensamble/). La pieza gira menos que el servo (bielas y tornillos):
  el puente MQTT convierte con el archivo de --factores. Las piezas del lab que no estén en GEMELO_LAB se omiten
  (o se cambian por su stl_si_falta, avisando).
- clasica: mallas de la cabeza InMoov clásica (servidor/gemelo/ros/modelos/inmoov_clasica)
  para cráneo, cara, mandíbula y ojos; cejas, párpados, mejillas, labio y frente siguen como cajas.
- cajas: solo cajas y esferas, sin descargar nada.

Capas (opción --capa), como la cabeza real: piezas impresas movidas por servos bajo una piel de silicona.
- mecanismo: todo lo que no es piel (cuello, soportes, ojos, cajas de cejas, párpados, mejillas, labio y frente).
- piel: lo que recubre (clasica: cráneo, cara, orejas y mandíbula; cajas: la caja de la cabeza y la mandíbula;
  i2head: las piezas con capa: piel en ensamble.yaml).
- tornilleria: tornillos, tuercas y arandelas (solo i2head: los «tornillos» de cada subensamble; mallas CC0 de
  tornilleria/tornilleria.py). En clasica y cajas sale sin dibujos.
- todo (por defecto): todas juntas.
Todas las capas tienen los mismos eslabones y articulaciones: el visor dibuja la piel y la tornillería sobre los
mismos marcos /tf que publica el único robot_state_publisher (el de la capa mecanismo), así que no hay TF duplicados.

Uso: GEMELO_MODELO=cajas uv run --with pyyaml herramientas/generar_urdf.py [servos.yaml] [--capa piel] > inmoov_cabeza.urdf
     GEMELO_LAB=<carpeta con las STL del lab> (por defecto /opt/modelos/lab, la del contenedor)
     GEMELO_MODELO=i2head ... --factores /tmp/factores.json   (además escribe la relación servo → pieza)
"""
import argparse
import json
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
CAPAS = ("todo", "mecanismo", "piel", "tornilleria")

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


def rango(s: dict) -> tuple[float, float, float]:
    """(min, neutro, max) del servo en grados; sin calibrar, 90 ± 45."""
    neutro = s.get("neutro") if s.get("neutro") is not None else 90
    lo = s.get("min") if s.get("min") is not None else neutro - 45
    hi = s.get("max") if s.get("max") is not None else neutro + 45
    return lo, neutro, hi


def generar(servos: dict, modelo: str = "i2head", capa: str = "todo") -> str:
    if modelo == "i2head":
        return generar_i2head(servos, capa)
    if modelo not in ("clasica", "cajas"):
        raise SystemExit(f"GEMELO_MODELO debe ser i2head, clasica o cajas, no {modelo!r}")
    if capa not in CAPAS:
        raise SystemExit(f"--capa debe ser una de {CAPAS}, no {capa!r}")
    faltan = set(PIEZAS) ^ set(servos)
    if faltan:
        raise SystemExit(f"servos.yaml y PIEZAS no calzan: {sorted(faltan)}")
    robot = "inmoov_cabeza" if capa == "todo" else f"inmoov_cabeza_{capa}"
    partes = ['<?xml version="1.0"?>', f'<robot name="{robot}">', '<link name="base"/>']
    for nombre, (padre, eje, xyz, forma, tam, color) in PIEZAS.items():
        s = servos[nombre]
        lo, neutro, hi = rango(s)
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
                         if capa == "todo" or (capa != "tornilleria" and es_piel == (capa == "piel")))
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


# --- Modelo i2head ---------------------------------------------------------------------------------
# Ensamble: dónde va cada pieza y cada articulación (marco NewHead_origin de Artur, mm). Se busca junto al
# repo y, en el contenedor ros, donde lo copia el Dockerfile.
ENSAMBLES = [Path(__file__).resolve().parent.parent / "servidor/gemelo/ros/modelos/i2head/ensamble.yaml",
             Path("/opt/modelos/share/inmoov_i2head/ensamble.yaml")]
MALLAS_I2 = "package://inmoov_i2head/meshes"
# Piezas del lab (base del cuello de Vicente): no se descargan. Están en la carpeta GEMELO_PIEZAS_LAB del servidor,
# montada aquí; el Dockerfile la publica como paquete ROS inmoov_lab. Las que falten se omiten.
MALLAS_LAB = "package://inmoov_lab/meshes"
CARPETA_LAB = Path(os.environ.get("GEMELO_LAB", "/opt/modelos/lab"))
# El URDF tiene X adelante; NewHead mira a -Y. Un eslabón que cuelga de base con este giro queda paralelo a NewHead.
GIRO_BASE = "0 0 1.570796"
R_BASE = [[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]  # NewHead → robot (+90° en Z)


def r_de_rpy(r: float, p: float, y: float) -> list[list[float]]:
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    return [[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr]]


def rpy_de_r(m: list[list[float]]) -> tuple[float, float, float]:
    p = -math.asin(max(-1.0, min(1.0, m[2][0])))
    if abs(math.cos(p)) > 1e-6:
        return math.atan2(m[2][1], m[2][2]), p, math.atan2(m[1][0], m[0][0])
    return math.atan2(-m[1][2], m[1][1]), p, 0.0


def mult(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def girar(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def juntar_subensambles(ruta: Path) -> dict:
    """ensamble.yaml más sus subensambles (ensamble/<nombre>.yaml, al lado): piezas y tornillos en un solo dict.

    Cada pieza y tornillo queda con su «subensamble». Un nombre repetido entre archivos es un error.
    (separar.py hace lo mismo; si cambia aquí, cambia allá.)
    """
    ens = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    ens.setdefault("piezas", {})
    ens.setdefault("tornillos", {})
    for sub in ens.get("subensambles", []):
        datos = yaml.safe_load((ruta.parent / "ensamble" / f"{sub}.yaml").read_text(encoding="utf-8"))
        for clave in ("piezas", "tornillos"):
            for nombre, p in (datos.get(clave) or {}).items():
                if nombre in ens[clave]:
                    raise SystemExit(f"{clave} {nombre!r} repetido en el subensamble {sub}")
                ens[clave][nombre] = {**p, "subensamble": sub}
    return ens


def cargar_ensamble() -> dict:
    ruta = os.environ.get("GEMELO_ENSAMBLE")
    candidatas = [Path(ruta)] if ruta else ENSAMBLES
    for c in candidatas:
        if c.exists():
            return juntar_subensambles(c)
    raise SystemExit(f"No encuentro ensamble.yaml de la i2Head en {[str(c) for c in candidatas]}")


def visual_malla(p: dict, pivote_mm, colores: dict, en_base: bool = False) -> str:
    """<visual> de una pieza del ensamble, en el marco de su eslabón (paralelo a NewHead, origen en el pivote).

    en_base: el eslabón es la raíz «base» (X adelante), así que la pose se gira de NewHead al robot.
    Pieza sin malla (forma: caja o cilindro): caja o cilindro del URDF, centrado en pose_mm.
    """
    giro = R_BASE if en_base else [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]]
    xyz = [round(v / 1000, 6) for v in girar(giro, [p["pose_mm"][k] - pivote_mm[k] for k in range(3)])]
    color = p["grupo"]
    material = f'<material name="i2_{color}"><color rgba="{colores[color]}"/></material>'
    if p.get("forma") in ("caja", "cilindro"):  # primitivas: Lichtblick no las gira, van sin GIRO_MALLA
        rpy = rpy_de_r(mult(giro, r_de_rpy(*p["rpy"])))
        if p["forma"] == "caja":
            t = [round(v / 1000, 6) for v in p["tam_mm"]]
            geom = f'<box size="{t[0]} {t[1]} {t[2]}"/>'
        else:
            geom = f'<cylinder radius="{round(p["d_mm"] / 2000, 6)}" length="{round(p["h_mm"] / 1000, 6)}"/>'
        return (f'<visual><origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}" rpy="{rpy[0]:.6f} {rpy[1]:.6f} {rpy[2]:.6f}"/>'
                f'<geometry>{geom}</geometry>{material}</visual>')
    # Lichtblick gira la malla +90° en X al cargarla (Y-up); GIRO_MALLA lo deshace antes de la pose real.
    rpy = rpy_de_r(mult(giro, mult(r_de_rpy(*p["rpy"]), r_de_rpy(*(float(v) for v in GIRO_MALLA.split())))))
    if "obj" in p:
        archivo, esc = p["obj"], p["escala"]
    else:
        archivo = p["stl"] if p.get("componente") is None else f'{p["stl"][:-4]}-c{p["componente"]}.stl'
        esc = 0.001
    mallas = MALLAS_LAB if p.get("origen") == "lab" else MALLAS_I2
    return (f'<visual><origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}" rpy="{rpy[0]:.6f} {rpy[1]:.6f} {rpy[2]:.6f}"/>'
            f'<geometry><mesh filename="{mallas}/{escape(archivo)}" scale="{esc} {esc} {esc}"/></geometry>'
            f'{material}</visual>')


# Tornillería: norma → clase, como en tornilleria/cotas.yaml (tuercas y arandelas no llevan largo).
SIN_LARGO = {"ISO4032": "tuerca", "ISO7089": "arandela"}


def archivo_tornillo(t: dict) -> str:
    """Nombre de la STL que escribe tornilleria.py para este tornillo (mismo criterio que su nombre_archivo)."""
    if t["norma"] in SIN_LARGO:
        return f'{SIN_LARGO[t["norma"]]}_{t["norma"]}_{t["metrica"]}.stl'
    return f'tornillo_{t["norma"]}_{t["metrica"]}x{float(t["largo_mm"]):g}.stl'


def rpy_hacia(d) -> list[float]:
    """rpy (rad) de un giro que lleva +Z (eje del tornillo hacia la punta) a la dirección d."""
    n = math.sqrt(sum(v * v for v in d))
    z = [v / n for v in d]
    a = [1.0, 0.0, 0.0] if abs(z[0]) < 0.9 else [0.0, 1.0, 0.0]
    x = [a[k] - sum(a[i] * z[i] for i in range(3)) * z[k] for k in range(3)]
    nx = math.sqrt(sum(v * v for v in x))
    x = [v / nx for v in x]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    return list(rpy_de_r([[x[i], y[i], z[i]] for i in range(3)]))


def visual_tornillo(t: dict, pivote_mm, colores: dict, en_base: bool = False) -> str:
    """<visual> de un tornillo: su STL (origen en la cara de apoyo, +Z hacia la punta) en cabeza_mm, apuntando a dir."""
    p = {"pose_mm": t["cabeza_mm"], "rpy": rpy_hacia(t["dir"]), "stl": archivo_tornillo(t), "grupo": "perno"}
    return visual_malla(p, pivote_mm, colores, en_base)


def origen_joint(padre: str, piv, piv_padre, base_mm) -> str:
    """<origin> de una articulación: desde base (raíz, X adelante) o desde otro eslabón paralelo a NewHead."""
    if padre == "base":
        xyz = [round(v / 1000, 6) for v in girar(R_BASE, [piv[k] - base_mm[k] for k in range(3)])]
        return f'<origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}" rpy="{GIRO_BASE}"/>'
    xyz = [round((piv[k] - piv_padre[k]) / 1000, 6) for k in range(3)]
    return f'<origin xyz="{xyz[0]} {xyz[1]} {xyz[2]}" rpy="0 0 0"/>'


def relacion(a: dict, s: dict) -> float:
    """rad de la pieza por rad de mando del servo (cuello): biela o engranaje × carrera real del servo / 180°."""
    return a["relacion"] * (s.get("carrera_grados") or 180) / 180


def generar_i2head(servos: dict, capa: str = "todo") -> str:
    """URDF de la i2Head: base y cuello (4 servos, 3 bielas) + eslabón fijo cabeza + 16 articulaciones de la cara.

    Cadena: base → cuello_adelante → cuello_izq → cuello_der (fija) → cuello_giro → cabeza → cara.
    cuello_der no es un grado de libertad: los dos pistones laterales dan un solo alabeo (cuello_izq). En el URDF
    es una articulación fija de largo cero; puente.py promedia los dos servos laterales en cuello_izq.
    Las bielas del cuello son prismáticas con <mimic> (robot_state_publisher las calcula; puente.py también las
    publica, por si acaso).
    """
    if capa not in CAPAS:
        raise SystemExit(f"--capa debe ser una de {CAPAS}, no {capa!r}")
    ens = cargar_ensamble()
    arts, bielas, colores = ens["articulaciones"], ens.get("bielas", {}), ens["colores"]
    faltan = set(servos) ^ set(arts)
    if faltan:
        raise SystemExit(f"servos.yaml y ensamble.yaml no calzan: {sorted(faltan)}")
    base_mm = ens["base"]["origen_mm"]
    omitidas, cambiadas = [], []

    def visuales(eslabon: str, piv, en_base: bool = False) -> str:
        out = []
        for nombre, p in ens["piezas"].items():
            if not p.get("usar", True) or p["eslabon"] != eslabon or capa not in ("todo", p["capa"]):
                continue
            if p.get("origen") == "lab" and not (CARPETA_LAB / p["stl"]).exists():
                if p.get("stl_si_falta") and (CARPETA_LAB / p["stl_si_falta"]).exists():
                    cambiadas.append(f'{nombre} ({p["stl"]} → {p["stl_si_falta"]})')
                    p = {**p, "stl": p["stl_si_falta"]}
                else:
                    omitidas.append(nombre)
                    continue
            out.append(visual_malla(p, piv, colores, en_base))
        if capa in ("todo", "tornilleria"):
            out += [visual_tornillo(t, piv, colores, en_base) for t in ens["tornillos"].values()
                    if t["eslabon"] == eslabon and t.get("usar", True)]
        return "".join(out)

    robot = "inmoov_cabeza" if capa == "todo" else f"inmoov_cabeza_{capa}"
    partes = ['<?xml version="1.0"?>', f'<robot name="{robot}">', f'<link name="base">{visuales("base", base_mm, True)}</link>']
    pivotes = {"base": base_mm, "cabeza": (0, 0, 0)}
    pivotes.update({n: a["pivote_mm"] for n, a in arts.items()})
    for nombre, a in arts.items():
        piv = a["pivote_mm"]
        origen = origen_joint(a["padre"], piv, pivotes[a["padre"]], base_mm)
        partes.append(f'<link name="{nombre}">{visuales(nombre, piv)}</link>')
        lo, neutro, hi = rango(servos[nombre])
        vel_servo = math.radians(servos[nombre].get("vel_max_gps") or 60)
        if a.get("tipo") == "fija":
            partes.append(f'<joint name="{nombre}" type="fixed"><parent link="{a["padre"]}"/><child link="{nombre}"/>'
                          f'{origen}</joint>')
            continue
        inf, sup = a["limite_rad"]
        if "relacion" in a:  # cuello: la pieza gira «relacion» rad por rad de mando del servo
            vel = vel_servo * relacion(a, servos[nombre])
        else:  # cara: velocidad de la pieza = la del servo escalada por la biela
            vel = vel_servo * (sup - inf) / math.radians(hi - lo)
        partes.append(
            f'<joint name="{nombre}" type="revolute"><parent link="{a["padre"]}"/><child link="{nombre}"/>'
            f'{origen}<axis xyz="{a["eje"][0]} {a["eje"][1]} {a["eje"][2]}"/>'
            f'<limit lower="{inf}" upper="{sup}" effort="1" velocity="{vel:.3f}"/></joint>')
        if nombre == "cuello_giro":  # la cabeza (marco NewHead) cuelga del giro del cuello
            partes.append(f'<link name="cabeza">{visuales("cabeza", (0, 0, 0))}</link>')
            partes.append(f'<joint name="cabeza" type="fixed"><parent link="cuello_giro"/><child link="cabeza"/>'
                          f'{origen_joint("cuello_giro", (0, 0, 0), piv, base_mm)}</joint>')
    for nombre, b in bielas.items():
        k = b["mm_por_rad"] / 1000
        inf, sup = sorted(k * x for x in arts[b["sigue"]]["limite_rad"])
        partes.append(f'<link name="{nombre}">{visuales(nombre, b["pivote_mm"])}</link>')
        partes.append(
            f'<joint name="{nombre}" type="prismatic"><parent link="{b["padre"]}"/><child link="{nombre}"/>'
            f'{origen_joint(b["padre"], b["pivote_mm"], pivotes[b["padre"]], base_mm)}'
            f'<axis xyz="{b["eje"][0]} {b["eje"][1]} {b["eje"][2]}"/>'
            f'<limit lower="{inf:.4f}" upper="{sup:.4f}" effort="1" velocity="0.1"/>'
            f'<mimic joint="{b["sigue"]}" multiplier="{k}" offset="0"/></joint>')
    partes.append("</robot>")
    if omitidas:
        print(f"generar_urdf: {len(omitidas)} piezas del lab no están en {CARPETA_LAB}, se omiten: {', '.join(omitidas)}",
              file=sys.stderr)
    if cambiadas:
        print(f"generar_urdf: AVISO, en {CARPETA_LAB} falta la malla de {len(cambiadas)} piezas del lab y se dibuja la de "
              f"reemplazo: {', '.join(cambiadas)}", file=sys.stderr)
    return "\n".join(partes) + "\n"


def factores(servos: dict, modelo: str) -> dict:
    """Relación servo → pieza que aplica el puente MQTT (solo i2head; en los otros modelos, vacía).

    Por servo: su rango en grados (min, neutro, max) y el de la pieza en radianes (inf, sup), con signo.
    Cara: el neutro del servo es la pieza en 0 (pose de Artur); min y max llevan la pieza a inf y sup.
    Cuello: además «relacion» (rad de pieza por rad de mando, lineal y recortada a inf..sup) y «articulacion»,
    la articulación del URDF que mueve (cuello_der mueve cuello_izq al revés: el puente promedia los dos).
    «_bielas»: articulaciones prismáticas que copian a otra (nombre → [articulación, m por rad]).
    """
    if modelo != "i2head":
        return {}
    ens = cargar_ensamble()
    arts = ens["articulaciones"]
    out = {}
    for nombre, a in arts.items():
        lo, neutro, hi = rango(servos[nombre])
        destino = a.get("acople", nombre)
        inf, sup = arts[destino]["limite_rad"]
        f = {"min": lo, "neutro": neutro, "max": hi, "inf": inf, "sup": sup, "signo": a.get("signo", 1)}
        if "relacion" in a:
            f["relacion"] = round(relacion(a, servos[nombre]), 6)
            f["articulacion"] = destino
        out[nombre] = f
    out["_bielas"] = {n: [b["sigue"], b["mm_por_rad"] / 1000] for n, b in ens.get("bielas", {}).items()}
    return out


if __name__ == "__main__":
    args = argparse.ArgumentParser(description="URDF del gemelo de la cara desde servos.yaml")
    args.add_argument("servos", nargs="?", default="config/servos.yaml", type=Path)
    args.add_argument("--capa", choices=CAPAS, default="todo", help="mecanismo, piel, tornilleria o todo (por defecto)")
    args.add_argument("--factores", type=Path, help="escribe aquí (JSON) la relación servo → pieza para el puente")
    a = args.parse_args()
    datos = yaml.safe_load(a.servos.read_text(encoding="utf-8"))
    modelo = os.environ.get("GEMELO_MODELO", "i2head")
    sys.stdout.write(generar(datos["servos"], modelo, a.capa))
    if a.factores:
        a.factores.write_text(json.dumps(factores(datos["servos"], modelo), indent=1), encoding="utf-8")
