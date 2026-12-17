"""Genera las mallas de los servos de la i2Head desde las cotas de servodim.py.

Son modelos propios (CC0): cuerpo, orejas con sus agujeros, tapa del eje y estriado, sin piezas de terceros.
Los modelos de servo que hay en internet (GrabCAD y otros) piden cuenta o no permiten redistribuirlos.
Corre al construir el contenedor ros (etapa piel del Dockerfile); necesita trimesh y manifold3d (uniones y restas).

Uso: python3 modelo_servo.py <carpeta de salida>      → servo_JX-PDI-1109MG.stl, servo_JX-PDI-6221MG.stl
"""
import sys
from pathlib import Path

import trimesh
from servodim import DIM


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


if __name__ == "__main__":
    salida = Path(sys.argv[1])
    salida.mkdir(parents=True, exist_ok=True)
    for nombre, d in DIM.items():
        m = servo(d)
        ruta = salida / f"servo_{nombre}.stl"
        m.export(ruta)
        print(f"{ruta.name}: {len(m.faces)} triángulos, cerrada={m.is_watertight}, caja {m.bounds.round(1).tolist()} mm")
