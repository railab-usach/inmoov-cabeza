"""Genera la piel de silicona de la i2Head desde los moldes oficiales (se corre al construir el contenedor ros).

La piel real se cuela entre los machos exteriores del molde (OuterBottomMoldMaleV2 + OuterTopMoldMaleV1). Aquí:
1. Se cierra el molde (la tapa va sobre el inferior con la matriz de parametros.yaml).
2. Se rellenan los dos machos en una grilla de vóxeles (paridad de rayos en Z: las STL son cerradas).
3. La cavidad = vóxeles vacíos encerrados por el molde (lo que no ve el exterior en al menos 5 de 6 direcciones).
4. Su borde que toca el molde (marching cubes) es la cara exterior de la silicona.
5. Se lleva al marco NewHead de la cabeza, se cortan los agujeros de ojos y boca, se separa la mandíbula,
   se simplifica y se escribe piel_cara.stl (eslabón cabeza) y piel_mandibula.stl (eslabón mandibula), en mm.

Las STL de salida derivan de los moldes (CC BY-NC): no van a git.
Uso: python3 generar_piel.py <carpeta de los moldes> <ensamble.yaml> <parametros.yaml> <carpeta de salida>
     (los moldes que falten en su carpeta se bajan de inmoov.fr)
Dependencias (versiones fijadas en el Dockerfile): numpy, scipy, trimesh, scikit-image, fast-simplification, pyyaml.
"""
import sys
import time
import urllib.request
from pathlib import Path

import fast_simplification
import numpy as np
import trimesh
import yaml
from scipy import ndimage
from skimage import measure

INICIO = time.time()
OFICIAL = "https://inmoov.fr/wp-content/uploads/stl/i2Head"


def log(msg: str) -> None:
    print(f"[piel {time.time() - INICIO:5.1f} s] {msg}", flush=True)


def voxelizar(m: trimesh.Trimesh, xs, ys, zs) -> np.ndarray:
    """Sólido de una malla cerrada en la grilla (xs, ys, zs): paridad de un rayo vertical por cada columna (x, y)."""
    p, nx, ny, nz = xs[1] - xs[0], len(xs), len(ys), len(zs)
    cols, alturas = [], []
    tri = m.triangles
    for i in range(0, len(tri), 20000):
        t = tri[i:i + 20000]
        lo, hi = t[:, :, :2].min(1), t[:, :, :2].max(1)
        ix0 = np.clip(np.ceil((lo[:, 0] - xs[0]) / p), 0, nx).astype(int)
        ix1 = np.clip(np.floor((hi[:, 0] - xs[0]) / p), -1, nx - 1).astype(int)
        iy0 = np.clip(np.ceil((lo[:, 1] - ys[0]) / p), 0, ny).astype(int)
        iy1 = np.clip(np.floor((hi[:, 1] - ys[0]) / p), -1, ny - 1).astype(int)
        cx, cy = np.maximum(ix1 - ix0 + 1, 0), np.maximum(iy1 - iy0 + 1, 0)
        n = cx * cy
        k = np.repeat(np.arange(len(t)), n)  # un par (triángulo, columna) por cada columna de su caja
        j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        gx = ix0[k] + j // np.maximum(cy[k], 1)
        gy = iy0[k] + j % np.maximum(cy[k], 1)
        px, py = xs[gx], ys[gy]
        a, b, c = t[k, 0], t[k, 1], t[k, 2]
        d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        ok = np.abs(d) > 1e-12
        d = np.where(ok, d, 1.0)
        w1 = ((b[:, 1] - c[:, 1]) * (px - c[:, 0]) + (c[:, 0] - b[:, 0]) * (py - c[:, 1])) / d
        w2 = ((c[:, 1] - a[:, 1]) * (px - c[:, 0]) + (a[:, 0] - c[:, 0]) * (py - c[:, 1])) / d
        w3 = 1 - w1 - w2
        dentro = ok & (w1 >= 0) & (w2 >= 0) & (w3 >= 0)
        z = w1 * a[:, 2] + w2 * b[:, 2] + w3 * c[:, 2]
        cols.append((gx * ny + gy)[dentro])
        alturas.append(z[dentro])
    col, z = np.concatenate(cols), np.concatenate(alturas)
    orden = np.lexsort((z, col))
    col, z = col[orden], z[orden]
    # cada columna entra y sale: pares (z0, z1). Columnas con n.º impar de cortes (rozan una arista) se descartan.
    u, ini, cuenta = np.unique(col, return_index=True, return_counts=True)
    impares = u[cuenta % 2 == 1]
    if len(impares):
        malas = np.isin(col, impares)
        col, z = col[~malas], z[~malas]
    z0, z1, c = z[0::2], z[1::2], col[0::2]
    k0 = np.clip(np.ceil((z0 - zs[0]) / p), 0, nz).astype(int)
    k1 = np.clip(np.floor((z1 - zs[0]) / p) + 1, 0, nz).astype(int)
    dif = np.zeros((nx * ny, nz + 1), np.int16)
    np.add.at(dif, (c, k0), 1)
    np.add.at(dif, (c, k1), -1)
    return (np.cumsum(dif, axis=1)[:, :nz] > 0).reshape(nx, ny, nz)


def bajar(carpeta: Path, nombre: str) -> Path:
    """Molde oficial: lo baja de inmoov.fr si no está (sin User-Agent de navegador el servidor responde 403)."""
    ruta = carpeta / f"{nombre}.stl"
    if not ruta.exists():
        carpeta.mkdir(parents=True, exist_ok=True)
        pedido = urllib.request.Request(f"{OFICIAL}/{nombre}.stl", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(pedido, timeout=120) as r:
            ruta.write_bytes(r.read())
        log(f"bajado {nombre}.stl ({ruta.stat().st_size / 1e6:.1f} MB)")
    return ruta


def matriz(m) -> np.ndarray:
    return np.array(m, dtype=float)


def main() -> None:
    moldes, ensamble, parametros, salida = (Path(a) for a in sys.argv[1:5])
    prm = yaml.safe_load(parametros.read_text(encoding="utf-8"))
    ens = yaml.safe_load(ensamble.read_text(encoding="utf-8"))
    salida.mkdir(parents=True, exist_ok=True)
    abajo, tapa = (trimesh.load(bajar(moldes, n)) for n in prm["moldes"])
    tapa.apply_transform(matriz(prm["tapa_a_molde_inferior"]))

    # 1-2. Molde cerrado en vóxeles (marco del molde inferior). El desfase irracional evita que un rayo pase justo
    # por una arista.
    p = float(prm["paso_mm"])
    lo = np.minimum(abajo.bounds[0], tapa.bounds[0]) - 3 + p * 0.0137
    hi = np.maximum(abajo.bounds[1], tapa.bounds[1]) + 3
    xs, ys, zs = (np.arange(lo[k], hi[k], p) for k in range(3))
    log(f"grilla {len(xs)}x{len(ys)}x{len(zs)} de {p} mm")
    solido = voxelizar(abajo, xs, ys, zs) | voxelizar(tapa, xs, ys, zs)
    log(f"molde: {solido.sum() * p**3 / 1000:.0f} cm3 (mallas: {(abajo.volume + tapa.volume) / 1000:.0f} cm3)")

    # 3. Cavidad: vacía y tapada por el molde en al menos 5 de las 6 direcciones; la componente más grande.
    tapado = np.zeros(solido.shape, np.int8)
    for eje in range(3):
        tapado += np.maximum.accumulate(solido, axis=eje)
        tapado += np.flip(np.maximum.accumulate(np.flip(solido, eje), axis=eje), eje)
    cav = ~solido & (tapado >= 5)
    del tapado
    etiquetas, n = ndimage.label(cav)
    cav = etiquetas == (np.argmax(ndimage.sum(cav, etiquetas, range(1, n + 1))) + 1)
    del etiquetas
    log(f"cavidad: {cav.sum() * p**3 / 1000:.0f} cm3")

    # 4. Superficie que toca el molde (descarta la tapa de la abertura del cuello).
    v, f, _, _ = measure.marching_cubes(np.pad(ndimage.gaussian_filter(cav.astype(np.float32), 0.8), 2), 0.5)
    v = (v - 2) * p + lo
    piel = trimesh.Trimesh(v, f[:, ::-1], process=True)
    dist = ndimage.distance_transform_edt(~solido) * p
    idx = np.clip(np.round((piel.triangles_center - lo) / p).astype(int), 0, np.array(solido.shape) - 1)
    piel.update_faces(dist[idx[:, 0], idx[:, 1], idx[:, 2]] <= 2.5 * p)
    piel.remove_unreferenced_vertices()
    piel = max(piel.split(only_watertight=False), key=lambda k: k.area)
    del solido, dist, cav
    trimesh.smoothing.filter_taubin(piel, iterations=prm.get("suavizado", 0))  # borra los escalones de los vóxeles
    log(f"superficie: {len(piel.faces)} caras")

    # 5. Marco NewHead, agujeros y mandíbula.
    piel.apply_transform(matriz(prm["molde_inferior_a_cabeza"]))
    c = piel.triangles_center
    arts = ens["articulaciones"]
    borrar = np.zeros(len(c), bool)
    o = prm["ojos"]
    for lado in ("der", "izq"):
        cx = arts[f"ojo_{lado}_lateral"]["pivote_mm"][0]
        _, cy, cz = arts[f"ojo_{lado}_vertical"]["pivote_mm"]
        cz -= o.get("bajar_mm", 0.0)  # el párpado inferior baja más de lo que sube el superior
        a, b = o["ancho_r"] * o["radio_mm"], o["alto_r"] * o["radio_mm"]
        borrar |= (c[:, 1] < cy) & (((c[:, 0] - cx) / a) ** 2 + ((c[:, 2] - cz) / b) ** 2 <= 1)
    mand, bo = prm["mandibula"], prm["boca"]
    borrar |= (c[:, 1] < bo["y_max_mm"]) & ((c[:, 0] / bo["ancho_mm"]) ** 2
                                           + ((c[:, 2] - mand["z_mm"]) / bo["alto_mm"]) ** 2 <= 1)
    log(f"agujeros de ojos y boca: {borrar.sum()} caras")
    es_mandibula = (c[:, 2] < mand["z_mm"]) & (c[:, 1] < mand["y_max_mm"])

    for nombre, mascara in (("piel_cara", ~es_mandibula & ~borrar), ("piel_mandibula", es_mandibula & ~borrar)):
        parte = piel.submesh([np.where(mascara)[0]], append=True)
        parte = max(parte.split(only_watertight=False), key=lambda k: k.area)
        meta = prm["caras"][nombre]
        if len(parte.faces) > meta:
            vv, ff = fast_simplification.simplify(parte.vertices.astype(np.float32), parte.faces.astype(np.int64),
                                                  target_reduction=1 - meta / len(parte.faces))
            parte = trimesh.Trimesh(vv, ff)
        parte.export(salida / f"{nombre}.stl")
        log(f"{nombre}.stl: {len(parte.faces)} caras, caja {parte.bounds.round(1).tolist()}")


if __name__ == "__main__":
    main()
