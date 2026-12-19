"""Interferencias entre ocurrencias del ensamble (pose neutra), con las mismas transformadas que Fusion."""
import os
import json, itertools
import numpy as np, trimesh, manifold3d as m3
F = os.environ.get("FUSION_TRABAJO", os.path.expanduser("~/inmoov-fusion"))
d = json.load(open(F + "/ensamble_resuelto.json", encoding="utf-8"))
items = [dict(p, tipo="P") for p in d["piezas"]] + [dict(t, tipo="T") for t in d["tornillos"]]
cache = {}
def malla(a):
    if a not in cache:
        cache[a] = trimesh.load(F + "/mallas/" + a, force="mesh")
    return cache[a]
objs = []
for it in items:
    m = malla(it["archivo"]).copy(); m.apply_transform(np.array(it["M"]))
    try:
        mf = m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
        ok = mf.status() == m3.Error.NoError and not mf.is_empty()
    except Exception:
        mf, ok = None, False
    objs.append((it, m, mf if ok else None, m.bounds))
print("no estancas:", sorted({o[0]["archivo"] for o in objs if o[2] is None}))
res = []
for (a, ma, fa, ba), (b, mb, fb, bb) in itertools.combinations(objs, 2):
    lo = np.maximum(ba[0], bb[0]); hi = np.minimum(ba[1], bb[1])
    if np.any(hi - lo < 0.5):
        continue
    if a["tipo"] == "T" and b["tipo"] == "T":
        continue
    if fa is None or fb is None:
        res.append((a["nombre"], b["nombre"], None, None, "sin_estanqueidad")); continue
    inter = fa ^ fb
    if inter.is_empty():
        continue
    v = inter.volume()
    if v < 0.05:
        continue
    mm = inter.to_mesh(); im = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)
    # espesor de penetración ≈ 2·V/A de cada trozo de la intersección (exacto para una lámina); se toma el mayor
    esp = 0.0
    for parte in im.split(only_watertight=False):
        if parte.area > 0:
            esp = max(esp, 2 * abs(parte.volume) / parte.area)
    res.append((a["nombre"], b["nombre"], round(v, 2), round(esp, 2), a["tipo"] + b["tipo"]))
json.dump(res, open(F + "/interferencias.json", "w"), ensure_ascii=False, indent=0)
PP = sorted([r for r in res if r[4] == "PP" and r[3] and r[3] > 0.5], key=lambda r: -r[3])
print("pieza-pieza > 0,5 mm:", len(PP))
for r in PP: print(r)
une = {t["nombre"]: set(t.get("une") or []) for t in d["tornillos"]}
TP = [r for r in res if r[4] in ("PT", "TP") and r[3] and r[3] > 0.5]
fuera = []
for r in TP:
    t, p = (r[0], r[1]) if r[4] == "TP" else (r[1], r[0])
    if p not in une.get(t, set()):
        fuera.append((t, p, r[2], r[3]))
print("tornillo-pieza > 0,5 mm:", len(TP), "de ellos con pieza que NO está en «une»:", len(fuera))
for r in sorted(fuera, key=lambda r: -r[3])[:40]: print(r)
print("sin estanqueidad:", [r for r in res if r[4] == "sin_estanqueidad"][:20])
