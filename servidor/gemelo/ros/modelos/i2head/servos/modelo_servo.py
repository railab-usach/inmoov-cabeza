"""Genera las mallas de los servos de la i2Head del lab desde las cotas de servodim.py.

Son modelos propios (CC0): cuerpo, orejas con sus agujeros, tapa del eje y estriado, sin piezas de terceros.
Los modelos de servo que hay en internet (GrabCAD y otros) piden cuenta o no permiten redistribuirlos.
Corre al construir el contenedor ros (etapa piel del Dockerfile); necesita trimesh y manifold3d (uniones y restas).

Uso: python3 modelo_servo.py <carpeta de salida>      → servo_TowerPro-MG90S.stl, servo_rojo-20kg-270.stl,
                                                        servo_TowerPro-MG996R.stl y los brazos brazo_MG90S.stl,
                                                        brazo_MG90S_ojo.stl, brazo_disco_rojo-20kg.stl,
                                                        brazo_cruz_rojo-20kg.stl (cotas supuestas: BRAZOS en servodim.py)
"""
import math
import sys
from pathlib import Path

import trimesh
from servodim import BRAZOS, DIM


def servo(d: dict) -> trimesh.Trimesh:
    L, W, H, a = d["L"], d["W"], d["H"], d["a"]
    cx = L / 2 - a  # centro del cuerpo: el eje queda a «a» mm de un extremo
    cuerpo = trimesh.creation.box((L, W, H))
    cuerpo.apply_translation((cx, 0, H / 2))
    oreja = trimesh.creation.box((d["span"], W, d["t_oreja"]))
    oreja.apply_translation((cx, 0, d["z_oreja"] + d["t_oreja"] / 2))
    s = cuerpo.union(oreja)
    for lado in (-1, 1):
        for y in d["agujeros_y"]:
            c = trimesh.creation.cylinder(d["d_agujero"] / 2, d["t_oreja"] + 2, sections=24)
            c.apply_translation((cx + lado * d["paso_agujeros"] / 2, y, d["z_oreja"] + d["t_oreja"] / 2))
            s = s.difference(c)
    tapa = trimesh.creation.cylinder(d["boss_d"] / 2, d["H_total"] - H, sections=48)
    tapa.apply_translation((0, 0, (H + d["H_total"]) / 2))
    estriado = trimesh.creation.cylinder(d["spline_d"] / 2, d["z_spline"] - d["H_total"], sections=24)
    estriado.apply_translation((0, 0, (d["H_total"] + d["z_spline"]) / 2))
    return s.union(tapa).union(estriado)


def agujeros_eje(m: trimesh.Trimesh, b: dict, z_buje: float) -> trimesh.Trimesh:
    """Resta el agujero central del tornillo (d_centro, pasante) y el estriado (estriado_d × estriado_hondo desde
    z_buje, la cara del buje que mira al servo, hacia afuera)."""
    if b.get("d_centro"):
        c = trimesh.creation.cylinder(b["d_centro"] / 2, 40.0, sections=20)
        m = m.difference(c)
    if b.get("estriado_d"):
        h = b["estriado_hondo"]
        c = trimesh.creation.cylinder(b["estriado_d"] / 2, h + 1.0, sections=24)
        c.apply_translation((0, 0, z_buje + (h - 1.0) / 2))
        m = m.difference(c)
    return m


def brazo(b: dict) -> trimesh.Trimesh:
    """Brazo de servo: aspa (buje + brazo con punta redonda y agujeros), cruz (2 brazos + buje) o disco.
    Marco en servodim.BRAZOS."""
    if b["tipo"] == "cruz":
        e, a, L = b["espesor"], b["ancho"], b["largo"]
        m = trimesh.creation.cylinder(b["buje_d"] / 2, b["buje_alto"] + e, sections=40)
        m.apply_translation((0, 0, -(b["buje_alto"] + e) / 2))
        for giro in (0.0, 90.0):
            barra = trimesh.creation.box((L - a, a, e))
            for s in (-1, 1):
                punta = trimesh.creation.cylinder(a / 2, e, sections=30)
                punta.apply_translation((s * (L - a) / 2, 0, 0))
                barra = barra.union(punta)
            barra.apply_translation((0, 0, -e / 2))
            barra.apply_transform(trimesh.transformations.rotation_matrix(math.radians(giro), (0, 0, 1)))
            m = m.union(barra)
        for k in range(4):
            for ra in b["agujeros_r"]:
                c = trimesh.creation.cylinder(b["d_agujero"] / 2, 3 * e, sections=20)
                c.apply_translation((ra * math.cos(k * math.pi / 2), ra * math.sin(k * math.pi / 2), -e / 2))
                m = m.difference(c)
        return agujeros_eje(m, b, -(b["buje_alto"] + e))
    if b["tipo"] == "disco":
        disco = trimesh.creation.cylinder(b["d"] / 2, b["espesor"], sections=64)
        disco.apply_translation((0, 0, -b["espesor"] / 2))
        buje = trimesh.creation.cylinder(b["buje_d"] / 2, b["buje_alto"], sections=32)
        buje.apply_translation((0, 0, -b["espesor"] - b["buje_alto"] / 2))
        m = disco.union(buje)
        centro = trimesh.creation.cylinder(b["d_centro"] / 2, 3 * (b["espesor"] + b["buje_alto"]), sections=16)
        return m.difference(centro)
    z1, e, a = b["z_cara"], b["espesor"], b["ancho"]
    abajo = b.get("buje_abajo", -(z1 - e))  # el buje baja hasta z1 - e (cara inferior del brazo) o «buje_abajo»
    alto = z1 + abajo
    buje = trimesh.creation.cylinder(b["buje_d"] / 2, alto, sections=40)
    buje.apply_translation((0, 0, z1 - alto / 2))
    r = b["largo"] - a / 2  # centro de la punta redonda
    barra = trimesh.creation.box((r, a, e))
    barra.apply_translation((r / 2, 0, z1 - e / 2))
    punta = trimesh.creation.cylinder(a / 2, e, sections=30)
    punta.apply_translation((r, 0, z1 - e / 2))
    m = buje.union(barra).union(punta)
    for ra in b["agujeros_r"]:
        c = trimesh.creation.cylinder(b["d_agujero"] / 2, 3 * e, sections=20)
        c.apply_translation((ra, 0, z1 - e / 2))
        m = m.difference(c)
    return agujeros_eje(m, b, z1 - alto)


if __name__ == "__main__":
    salida = Path(sys.argv[1])
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, d in DIM.items():
        m = servo(d)
        ruta = salida / f"servo_{nombre}.stl"
        m.export(ruta)
        print(f"{ruta.name}: {len(m.faces)} triángulos, cerrada={m.is_watertight}, caja {m.bounds.round(1).tolist()} mm")
    for nombre, b in BRAZOS.items():
        m = brazo(b)
        ruta = salida / f"brazo_{nombre}.stl"
        m.export(ruta)
        print(f"{ruta.name}: {len(m.faces)} triángulos, cerrada={m.is_watertight}, caja {m.bounds.round(1).tolist()} mm")
