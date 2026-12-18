#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Generador propio de tornilleria metrica simplificada (STL) para el gemelo InMoov.

Geometria dibujada desde las cotas de las normas (cotas.yaml); no usa mallas de terceros.

Convencion de ejes (todas las piezas):
  - eje del tornillo = Z, +Z hacia la punta;
  - origen en la cara de apoyo: bajo la cabeza (cilindrica, boton, alomada), en el plano
    enrasado de la superficie (avellanados), en la cara superior (prisionero), o en la
    cara que apoya (tuerca y arandela, que crecen hacia +Z).
  Asi, un tornillo de largo L con tuerca: la tuerca va trasladada a z = espesor apretado.

Uso:
  python tornilleria.py lista.yaml [otra.yaml ...] -o salida/     # un STL por combinacion unica
  python tornilleria.py --prueba ejemplo.yaml      # estanqueidad, cotas, tiempo, determinismo
  python tornilleria.py --imagen ejemplo.yaml -o x.png   (requiere matplotlib)

YAML de entrada (una lista, o un diccionario nombre -> tornillo como en ensamble/*.yaml del gemelo;
los demas campos se ignoran y «usar: false» lo deja fuera):
  tornillos:
    - {norma: ISO4762, metrica: M3, largo_mm: 10}
    - {norma: ISO4032, metrica: M3}            # tuerca y arandela no llevan largo
"""
from __future__ import annotations

import argparse
import hashlib
import math
import os
import struct
import sys
import time

import numpy as np
import trimesh
import yaml
from manifold3d import CrossSection, Manifold

AQUI = os.path.dirname(os.path.abspath(__file__))
SEG = 32            # segmentos por vuelta (cabezas y canas)
DECIMALES = 5       # redondeo de vertices: 0,01 um, para que la salida sea determinista
RAIZ3 = math.sqrt(3.0)

_COTAS = None


def cotas() -> dict:
    global _COTAS
    if _COTAS is None:
        with open(os.path.join(AQUI, "cotas.yaml"), encoding="utf-8") as f:
            _COTAS = yaml.safe_load(f)
    return _COTAS


def _norma(norma: str) -> str:
    n = norma.upper().replace(" ", "").replace("-", "").replace("_", "")
    if n not in cotas()["normas"]:
        raise ValueError(f"norma no soportada: {norma} (hay {sorted(cotas()['normas'])})")
    return n


def _metrica(n: str, metrica) -> str:
    tabla = cotas()["normas"][n]["cotas"]
    m = str(metrica).upper().replace(",", ".")
    m = m[:-2] if m.endswith(".0") else m
    for cand in (m, "M" + m, "ST" + m, "ST" + m.lstrip("M")):
        if cand in tabla:
            return cand
    raise ValueError(f"{metrica} no esta en {n} (hay {list(tabla)})")


def cota(norma: str, metrica) -> dict:
    n = _norma(norma)
    return dict(cotas()["normas"][n]["cotas"][_metrica(n, metrica)])


# ---------------------------------------------------------------- primitivas
def _revolver(perfil, seg=SEG) -> Manifold:
    """perfil: lista de (r, z) cerrada (sin repetir el primero). Gira en torno a Z."""
    p = np.asarray(perfil, dtype=float)
    area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if area < 0:
        p = p[::-1]
    return Manifold.revolve(CrossSection([p.tolist()]), seg)


def _prisma_hex(s: float, z0: float, z1: float) -> Manifold:
    """Prisma hexagonal de entrecaras s (caras paralelas a X), entre z0 y z1."""
    return Manifold.cylinder(z1 - z0, s / RAIZ3, s / RAIZ3, 6).translate((0, 0, z0))


def _hueco_hex(s, t, z_cara, hacia=+1):
    """Hexagono interior: entra desde la cara z_cara una profundidad t (+ cono de broca 118)."""
    e = 0.02
    r = s / RAIZ3
    if hacia > 0:
        prisma = _prisma_hex(s, z_cara - e, z_cara + t)
        cono = Manifold.cylinder(r / math.tan(math.radians(59)), r, 0.0, 6).translate((0, 0, z_cara + t))
    else:
        prisma = _prisma_hex(s, z_cara - t, z_cara + e)
        h = r / math.tan(math.radians(59))
        cono = Manifold.cylinder(h, 0.0, r, 6).translate((0, 0, z_cara - t - h))
    return prisma + cono


def _hueco_cruz(m, prof, z_cara, hacia=+1):
    """Cruz tipo Phillips simplificada: dos ranuras de largo m y ancho 0,2 m."""
    a = 0.2 * m
    e = 0.02
    z0 = z_cara - e if hacia > 0 else z_cara - prof
    b1 = Manifold.cube((m, a, prof + e)).translate((-m / 2, -a / 2, z0))
    b2 = Manifold.cube((a, m, prof + e)).translate((-a / 2, -m / 2, z0))
    return b1 + b2


def _domo(a, k, h0, rf, n=7):
    """Cabeza abombada: cara plana superior de radio rf en z=-k y cuarto de elipse hasta
    el costado recto (radio a) que baja desde z=-h0 hasta la cara de apoyo."""
    return [(rf + (a - rf) * math.sin(th), -h0 - (k - h0) * math.cos(th))
            for th in np.linspace(0, math.pi / 2, n)]


def _cana(d, P, z0, L, punta="chaflan", c=None):
    """Perfil (r, z) de la cana desde z0 hasta L, con chaflan de entrada de rosca."""
    r = d / 2
    ch = 0.6134 * P if c is None else c        # profundidad de filete ISO (h3)
    return [(r, z0), (r, L - ch), (r - ch, L), (0.0, L)]


# ---------------------------------------------------------------- piezas
def _iso4762(c, L):
    dk, k, d = c["dk"], c["k"], c["d"]
    ch = round(0.05 * dk, 3)                                # chaflan del borde superior
    perfil = [(0.0, -k), (dk / 2 - ch, -k), (dk / 2, -k + ch), (dk / 2, 0.0)]
    perfil += _cana(d, c["P"], 0.0, L)
    return _revolver(perfil) - _hueco_hex(c["s"], c["t"], -k, +1)


def _iso7380(c, L):
    dk, k, d = c["dk"], c["k"], c["d"]
    domo = _domo(dk / 2, k, 0.15 * k, max(0.5 * dk / 2, c["s"] / RAIZ3 + 0.15))
    perfil = [(0.0, -k)] + domo + [(dk / 2, 0.0)] + _cana(d, c["P"], 0.0, L)
    return _revolver(perfil) - _hueco_hex(c["s"], c["t"], -k, +1)


def _avellanado(c, L, mando, punta=None):
    dk, k, d = c["dk"], c["k"], c["d"]
    if L <= k:
        raise ValueError(f"largo {L} <= altura de cabeza {k}")
    borde = (d + 2 * k - dk) / 2                            # 0 si dk es el teorico
    perfil = [(0.0, 0.0), (dk / 2, 0.0)]
    if borde > 1e-6:
        perfil.append((dk / 2, borde))
    if punta == "aguda":                                     # tornillo para madera: cono de punta de largo y
        y = min(c["y"], 0.6 * (L - k))
        perfil += [(d / 2, k), (d / 2, L - y), (0.1 * d, L), (0.0, L)]
    else:
        perfil += [(d / 2, k)] + _cana(d, c["P"], k, L)[1:]
    cuerpo = _revolver(perfil)
    if mando == "hexagono":
        return cuerpo - _hueco_hex(c["s"], c["t"], 0.0, +1)
    return cuerpo - _hueco_cruz(c["m"], 0.75 * k, 0.0, +1)


def _din7981(c, L):
    dk, k, d = c["dk"], c["k"], c["d"]
    domo = _domo(dk / 2, k, 0.45 * k, max(0.6 * dk / 2, 0.75 * c["m"] / 2))
    y = min(c["y"], 0.6 * L)
    punta = 0.2 * d                                          # punta C: roma, no aguda
    perfil = [(0.0, -k)] + domo + [(dk / 2, 0.0), (d / 2, 0.0), (d / 2, L - y), (punta / 2, L), (0.0, L)]
    return _revolver(perfil) - _hueco_cruz(c["m"], 0.6 * k, -k, +1)


def _iso4026(c, L):
    d, dp, P = c["d"], c["dp"], c["P"]
    ch = 0.6134 * P
    zp = L - (d - dp) / 2                                    # punta plana a 45 grados
    perfil = [(0.0, 0.0), (d / 2 - ch, 0.0), (d / 2, ch), (d / 2, zp), (dp / 2, L), (0.0, L)]
    return _revolver(perfil) - _hueco_hex(c["s"], c["t"], 0.0, +1)


def _iso4032(c):
    s, m, d = c["s"], c["m"], c["d"]
    e = 2 * s / RAIZ3
    r0 = c["dw"] / 2 + 0.1 * (s / 2 - c["dw"] / 2)          # circulo de la cara (sobre dw)
    dz = (e / 2 + 0.05 - r0) * math.tan(math.radians(30))   # chaflan de 30 grados
    biconico = _revolver([(0.0, 0.0), (r0, 0.0), (e / 2 + 0.05, dz),
                          (e / 2 + 0.05, m - dz), (r0, m), (0.0, m)], 48)
    hex_ = _prisma_hex(s, 0.0, m) ^ biconico
    agujero = Manifold.cylinder(m + 0.2, d / 2, d / 2, 24).translate((0, 0, -0.1))
    return hex_ - agujero


def _iso7089(c):
    return _revolver([(c["d1"] / 2, 0.0), (c["d2"] / 2, 0.0), (c["d2"] / 2, c["h"]), (c["d1"] / 2, c["h"])], 40)


def _canonica(man: Manifold) -> trimesh.Trimesh:
    """Malla con vertices redondeados y orden fijo: la salida no depende de hilos ni maquina."""
    mesh = man.to_mesh()
    v = np.round(np.asarray(mesh.vert_properties)[:, :3].astype(np.float64), DECIMALES) + 0.0
    f = np.asarray(mesh.tri_verts, dtype=np.int64)
    uv, inv = np.unique(v, axis=0, return_inverse=True)     # orden lexicografico de vertices
    f = inv.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    rot = np.argmin(f, axis=1)                               # rota sin cambiar el sentido
    f = np.stack([f[np.arange(len(f)), (rot + i) % 3] for i in range(3)], axis=1)
    f = f[np.lexsort((f[:, 2], f[:, 1], f[:, 0]))]
    return trimesh.Trimesh(uv, f, process=False)


def generar(norma: str, metrica, largo_mm: float | None = None) -> trimesh.Trimesh:
    """Devuelve la malla (mm) de la pieza. largo_mm se ignora en tuercas y arandelas."""
    n = _norma(norma)
    info = cotas()["normas"][n]
    c = cota(n, metrica)
    clase = info["clase"]
    if clase in ("tornillo", "prisionero"):
        if not largo_mm or largo_mm <= 0:
            raise ValueError(f"{n} {metrica}: falta largo_mm")
        L = float(largo_mm)
    if clase == "tuerca":
        man = _iso4032(c)
    elif clase == "arandela":
        man = _iso7089(c)
    elif clase == "prisionero":
        man = _iso4026(c, L)
    elif info["cabeza"] == "cilindrica":
        man = _iso4762(c, L)
    elif info["cabeza"] == "boton":
        man = _iso7380(c, L)
    elif info["cabeza"] == "avellanada":
        man = _avellanado(c, L, info["mando"], info.get("punta"))
    elif info["cabeza"] == "alomada":
        man = _din7981(c, L)
    else:
        raise ValueError(n)
    return _canonica(man)


def nombre_archivo(norma, metrica, largo_mm=None) -> str:
    n = _norma(norma)
    met = _metrica(n, metrica)
    clase = cotas()["normas"][n]["clase"]
    if clase == "tuerca":
        return f"tuerca_{n}_{met}.stl"
    if clase == "arandela":
        return f"arandela_{n}_{met}.stl"
    return f"tornillo_{n}_{met}x{float(largo_mm):g}.stl"


def stl_bytes(malla: trimesh.Trimesh) -> bytes:
    """STL binario con cabecera fija (sin fecha): byte a byte reproducible."""
    tri = malla.vertices[malla.faces]
    nor = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-30)
    reg = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    reg["n"], reg["v"] = nor, tri
    cab = b"tornilleria.py CC0-1.0 mm Z+ hacia la punta".ljust(80, b" ")
    return cab + struct.pack("<I", len(tri)) + reg.tobytes()


def leer_lista(rutas) -> list[tuple]:
    if isinstance(rutas, (str, os.PathLike)):
        rutas = [rutas]
    items = []
    for ruta in rutas:
        with open(ruta, encoding="utf-8") as f:
            datos = yaml.safe_load(f)
        lista = (datos.get("tornillos") or []) if isinstance(datos, dict) else datos
        items += list(lista.values()) if isinstance(lista, dict) else lista
    unicos = {}
    for it in items:
        if not it.get("usar", True):
            continue
        n = _norma(it["norma"])
        met = _metrica(n, it["metrica"])
        L = it.get("largo_mm")
        if cotas()["normas"][n]["clase"] in ("tuerca", "arandela"):
            L = None
        clave = (n, met, None if L is None else float(L))
        unicos.setdefault(clave, None)
    return sorted(unicos, key=lambda c: (c[0], c[1], c[2] or 0.0))


def escribir(lista, carpeta) -> list[tuple[str, str, int]]:
    os.makedirs(carpeta, exist_ok=True)
    salida = []
    for n, met, L in lista:
        datos = stl_bytes(generar(n, met, L))
        nombre = nombre_archivo(n, met, L)
        with open(os.path.join(carpeta, nombre), "wb") as f:
            f.write(datos)
        salida.append((nombre, hashlib.sha256(datos).hexdigest(), (len(datos) - 84) // 50))
    return salida


# ---------------------------------------------------------------- prueba
def medir(norma, metrica, L, malla) -> dict:
    """Mide en la malla las cotas que se comparan con la tabla."""
    n = _norma(norma)
    info = cotas()["normas"][n]
    v = malla.vertices
    r = np.hypot(v[:, 0], v[:, 1])
    out = {}
    if info["clase"] == "tuerca":
        out["s"] = np.ptp(v[:, 1]); out["m"] = np.ptp(v[:, 2]); out["d"] = 2 * r.min()
    elif info["clase"] == "arandela":
        out["d1"] = 2 * r.min(); out["d2"] = 2 * r.max(); out["h"] = np.ptp(v[:, 2])
    elif info["clase"] == "prisionero":
        out["d"] = 2 * r.max(); out["largo"] = v[:, 2].max() - v[:, 2].min()
        out["dp"] = 2 * r[np.isclose(v[:, 2], L)].max()
    else:
        zmin, zmax = v[:, 2].min(), v[:, 2].max()
        out["dk"] = 2 * r.max()
        if info["largo"] == "bajo_cabeza":
            out["k"] = -zmin; out["largo"] = zmax
            out["d"] = 2 * r[(v[:, 2] > 1e-6)].max()
        else:
            out["largo"] = zmax - zmin
            out["d"] = 2 * r[(v[:, 2] > cota(n, metrica)["k"] + 1e-6)].max()
            out["k"] = v[:, 2][np.isclose(r, out["d"] / 2) & (v[:, 2] > 1e-6)].min()
    if info.get("mando") == "hexagono":
        c = cota(n, metrica)
        z_cara = -c["k"] if info.get("largo") == "bajo_cabeza" else 0.0
        fondo = np.isclose(v[:, 2], z_cara + c["t"], atol=1e-4) & (r < c["s"] / RAIZ3 + 1e-4)
        out["s"] = RAIZ3 * r[fondo].max()
        out["t"] = v[fondo, 2].max() - z_cara
    return out


def prueba(ruta_lista, carpeta) -> bool:
    lista = leer_lista(ruta_lista)
    t0 = time.perf_counter()
    a = escribir(lista, os.path.join(carpeta, "corrida1"))
    t1 = time.perf_counter()
    b = escribir(lista, os.path.join(carpeta, "corrida2"))
    t2 = time.perf_counter()
    ok = True
    print(f"{'pieza':40s} {'tri':>5s} cerrada  cota: medido/tabla")
    for (n, met, L), (nom, h, ntri), (_, h2, _) in zip(lista, a, b):
        malla = generar(n, met, L)
        c = cota(n, met)
        med = medir(n, met, L, malla)
        tabla = dict(c)
        if L is not None:
            tabla["largo"] = L
        errores = []
        partes = []
        for clave, valor in med.items():
            ref = tabla.get(clave)
            if clave == "k" and cotas()["normas"][n]["clase"] == "prisionero":
                ref = None
            if ref is None:
                continue
            dif = abs(valor - ref)
            partes.append(f"{clave} {valor:.3f}/{ref:g}")
            if dif > 0.05:
                errores.append(f"{clave} {valor:.3f} != {ref}")
        cerr = malla.is_watertight and malla.is_winding_consistent and malla.volume > 0
        bien = cerr and not errores and h == h2 and ntri <= 2000
        ok &= bien
        print(f"{nom:40s} {ntri:5d} {'si' if cerr else 'NO':7s} {'  '.join(partes)}"
              f"{'' if bien else '  <-- FALLA ' + '; '.join(errores) + ('' if h == h2 else ' sha distinto')}")
    print(f"tiempo: corrida 1 {t1 - t0:.2f} s, corrida 2 {t2 - t1:.2f} s ({len(lista)} piezas)")
    print("determinismo: " + ("mismo sha256 en las dos corridas" if all(x[1] == y[1] for x, y in zip(a, b)) else "DISTINTO"))
    print("RESULTADO:", "OK" if ok else "FALLA")
    return ok


def imagen(ruta_lista, ruta_png):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    lista = leer_lista(ruta_lista)
    ncol = 4
    nfil = math.ceil(len(lista) / ncol)
    fig = plt.figure(figsize=(4 * ncol, 4.2 * nfil), dpi=110)
    luz = np.array([0.4, -0.5, -0.75]); luz /= np.linalg.norm(luz)
    for i, (n, met, L) in enumerate(lista):
        m = generar(n, met, L)
        ax = fig.add_subplot(nfil, ncol, i + 1, projection="3d")
        tri = m.vertices[m.faces].copy()
        tri[:, :, 2] *= -1                          # punta hacia abajo en el dibujo
        nor = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-12)
        brillo = 0.35 + 0.65 * np.clip(-(nor @ luz), 0, 1)
        col = np.c_[np.outer(brillo, [0.72, 0.74, 0.78]), np.ones(len(tri))]
        ax.add_collection3d(Poly3DCollection(tri, facecolors=col, edgecolors=(0, 0, 0, 0.12), linewidths=0.2))
        lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
        cen, rad = (lo + hi) / 2, (hi - lo).max() / 2 * 1.05
        ax.set_xlim(cen[0] - rad, cen[0] + rad); ax.set_ylim(cen[1] - rad, cen[1] + rad)
        ax.set_zlim(cen[2] - rad, cen[2] + rad); ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=28, azim=-55)
        ax.set_title(nombre_archivo(n, met, L)[:-4].replace("_", " ") + f"\n{len(m.faces)} triangulos", fontsize=9)
        ax.tick_params(labelsize=6)
    fig.suptitle("tornilleria.py (CC0): cotas de ISO 4762 / 7380 / 7046 / 10642, DIN 7981 / 7997, ISO 4032 / 7089 / 4026 [mm]",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(ruta_png)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lista", nargs="+", help="YAML con la lista de tornillos (norma, metrica, largo_mm); uno o varios")
    ap.add_argument("-o", "--salida", default="tornilleria_stl", help="carpeta (o PNG con --imagen)")
    ap.add_argument("--prueba", action="store_true", help="verifica cotas, estanqueidad y determinismo")
    ap.add_argument("--imagen", action="store_true", help="dibuja todas las piezas en un PNG")
    a = ap.parse_args(argv)
    if a.prueba:
        return 0 if prueba(a.lista, a.salida) else 1
    if a.imagen:
        imagen(a.lista, a.salida)
        return 0
    t0 = time.perf_counter()
    res = escribir(leer_lista(a.lista), a.salida)
    for nom, h, ntri in res:
        print(f"{nom}  {ntri} tri  sha256 {h[:16]}")
    print(f"{len(res)} STL en {a.salida} ({time.perf_counter() - t0:.2f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
