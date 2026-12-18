"""Piezas en el aire: menor distancia de cada pieza a cualquier otra ocurrencia (pose neutra)."""
import os
import json, numpy as np, trimesh, manifold3d as m3
F = os.environ.get("FUSION_TRABAJO", os.path.expanduser("~/inmoov-fusion"))
d = json.load(open(F + "/ensamble_resuelto.json", encoding="utf-8"))
items = [dict(p, tipo="P") for p in d["piezas"]] + [dict(t, tipo="T") for t in d["tornillos"]]
objs = []
for it in items:
    m = trimesh.load(F + "/mallas/" + it["archivo"], force="mesh"); m.apply_transform(np.array(it["M"]))
    try:
        mf = m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
        mf = mf if mf.status() == m3.Error.NoError and not mf.is_empty() else None
    except Exception:
        mf = None
    objs.append((it, m, mf))
S = 10.0
out = []
for i, (a, ma, fa) in enumerate(objs):
    if a["tipo"] != "P":
        continue
    best, quien = S, None
    for j, (b, mb, fb) in enumerate(objs):
        if i == j: continue
        if np.any(np.maximum(ma.bounds[0], mb.bounds[0]) - np.minimum(ma.bounds[1], mb.bounds[1]) > S): continue
        if fa is None or fb is None:
            g = trimesh.proximity.closest_point(mb, ma.sample(3000))[1].min()
        else:
            g = fa.min_gap(fb, S)
        if g < best: best, quien = g, b["nombre"]
    out.append((a["nombre"], a["eslabon"], round(float(best), 2), quien))
aire = sorted([o for o in out if o[2] > 0.5], key=lambda o: -o[2])
print(len(aire), "piezas a más de 0,5 mm de todo:")
for o in aire: print(o)
