"""Resuelve el ensamble i2head del gemelo en transformadas (marco NewHead, mm) para Fusion."""
import os
import json, sys
from pathlib import Path
import numpy as np, trimesh
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO/"herramientas"))
import generar_urdf as g  # r_de_rpy, rpy_hacia, juntar_subensambles, archivo_tornillo

F = Path(os.environ.get("FUSION_TRABAJO", os.path.expanduser("~/inmoov-fusion")))
MI2 = F/"opt/share/inmoov_i2head/meshes"; LAB = F/"opt/lab"; OUT = F/"mallas"; OUT.mkdir(exist_ok=True)
ENS = REPO/"servidor/gemelo/ros/modelos/i2head/ensamble.yaml"
ens = g.juntar_subensambles(ENS)

def T(R, t):
    m = np.eye(4); m[:3,:3] = np.array(R); m[:3,3] = t; return m

def guardar(mesh, nombre):
    ruta = OUT/nombre; mesh.export(ruta); return str(ruta)

piezas = []
for n, p in ens["piezas"].items():
    if not p.get("usar", True) or p.get("capa") == "piel":
        continue
    R = g.r_de_rpy(*p["rpy"])
    if p.get("forma") == "caja":
        archivo = f"caja_{'x'.join(f'{v:g}' for v in p['tam_mm'])}.stl"
        if not (OUT/archivo).exists(): guardar(trimesh.creation.box(p["tam_mm"]), archivo)
    elif p.get("forma") == "cilindro":
        archivo = f"cilindro_d{p['d_mm']:g}_h{p['h_mm']:g}.stl"
        if not (OUT/archivo).exists(): guardar(trimesh.creation.cylinder(p["d_mm"]/2, p["h_mm"], sections=48), archivo)
    elif "obj" in p:
        m = trimesh.load(MI2/p["obj"], force="mesh", skip_materials=True); m.apply_scale(p["escala"]*1000)
        archivo = p["obj"][:-4] + "_mm.stl"; guardar(m, archivo)
    else:
        archivo = p["stl"] if p.get("componente") is None else f'{p["stl"][:-4]}-c{p["componente"]}.stl'
        src = (LAB if p.get("origen") == "lab" else MI2)/archivo
        if not src.exists() and archivo == "05_SoporteColumnaCervical_alta.stl":
            src = LAB/"05_SoporteColumnaCervical_alta_aprox.stl"
        if not src.exists(): raise SystemExit(f"falta {src}")
        (OUT/archivo).write_bytes(src.read_bytes())
    piezas.append({"nombre": n, "sub": p["subensamble"], "archivo": archivo, "eslabon": p["eslabon"], "grupo": p["grupo"],
                   "M": T(R, p["pose_mm"]).tolist(), "servo": p.get("servo"), "modelo": p.get("modelo")})

tornillos = []
for n, t in ens["tornillos"].items():
    if not t.get("usar", True):
        continue
    archivo = g.archivo_tornillo(t)
    (OUT/archivo).write_bytes((MI2/archivo).read_bytes())
    R = g.r_de_rpy(*g.rpy_hacia(t["dir"]))
    tornillos.append({"nombre": n, "sub": t["subensamble"], "archivo": archivo, "eslabon": t["eslabon"], "grupo": "perno",
                      "M": T(R, t["cabeza_mm"]).tolist(), "une": t.get("une")})

datos = {"piezas": piezas, "tornillos": tornillos, "articulaciones": ens["articulaciones"], "bielas": ens["bielas"],
         "colores": ens["colores"], "base": ens["base"]}
(F/"ensamble_resuelto.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1))
print(len(piezas), "piezas,", len(tornillos), "tornillos,", len(set(x["archivo"] for x in piezas+tornillos)), "archivos")
from collections import Counter
print(Counter(x["sub"] for x in piezas), Counter(x["sub"] for x in tornillos))
print(Counter(x["eslabon"] for x in piezas))
