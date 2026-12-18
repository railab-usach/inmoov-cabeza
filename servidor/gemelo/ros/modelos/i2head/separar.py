"""Corta las STL oficiales que traen varias piezas en una por archivo (Python puro, sin numpy).

Algunas STL de la i2Head vienen con varias piezas juntas para imprimirlas de una vez
(por ejemplo EyebrowV3 trae las dos cejas). Este programa las separa en componentes
conexas: triángulos que comparten un vértice (redondeado a 0,001 mm) son de la misma pieza.
Las ordena por número de triángulos, de mayor a menor (los empates, igual que la versión con numpy
que se usó al alinear), y escribe Pieza-c0.stl, Pieza-c1.stl, ... junto a la original.
Es el mismo orden con que se alinearon las piezas (ensamble.yaml, campo `componente`).

Uso: python3 separar.py <carpeta de mallas> <ensamble.yaml>   (lee también sus subensambles, ensamble/*.yaml)
     python3 separar.py --bbox <archivo.stl>     (lista los componentes y su caja en mm)
"""
import struct
import sys
from pathlib import Path


def leer_stl(ruta: Path) -> list[tuple]:
    """Triángulos de una STL binaria: lista de (normal, v1, v2, v3), cada uno una tupla de 3 floats."""
    datos = ruta.read_bytes()
    if datos[:5] == b"solid" and b"facet" in datos[:300] and len(datos) != 84 + 50 * struct.unpack("<I", datos[80:84])[0]:
        raise SystemExit(f"{ruta}: STL de texto, no soportada")
    n = struct.unpack("<I", datos[80:84])[0]
    tris = []
    for i in range(n):
        f = struct.unpack_from("<12f", datos, 84 + 50 * i)
        tris.append((f[0:3], f[3:6], f[6:9], f[9:12]))
    return tris


def escribir_stl(ruta: Path, tris: list[tuple], nombre: str) -> None:
    cab = nombre.encode("ascii", "replace")[:80].ljust(80, b" ")
    partes = [cab, struct.pack("<I", len(tris))]
    for t in tris:
        partes.append(struct.pack("<12fH", *t[0], *t[1], *t[2], *t[3], 0))
    ruta.write_bytes(b"".join(partes))


def componentes(tris: list[tuple]) -> list[list[int]]:
    """Índices de triángulos de cada componente conexa, de la más grande a la más chica.

    Replica paso a paso la versión con numpy con que se alinearon las piezas, para que los empates
    (dos piezas con igual n.º de triángulos) salgan en el mismo orden: los vértices se numeran en
    orden lexicográfico de sus coordenadas redondeadas y el empate lo gana la raíz de número menor.
    """
    claves = [tuple(round(v[k] * 1000) for k in range(3)) for t in tris for v in t[1:]]  # = numpy.round(v, 3)
    ids = {k: i for i, k in enumerate(sorted(set(claves)))}
    padre = list(range(len(ids)))

    def raiz(a: int) -> int:
        while padre[a] != a:
            padre[a] = padre[padre[a]]
            a = padre[a]
        return a

    caras = [(ids[claves[3 * i]], ids[claves[3 * i + 1]], ids[claves[3 * i + 2]]) for i in range(len(tris))]
    for a, b, c in caras:
        ra, rb = raiz(a), raiz(b)
        padre[rb] = ra
        padre[raiz(c)] = ra
    grupos: dict[int, list[int]] = {}
    for i, cara in enumerate(caras):
        grupos.setdefault(raiz(cara[0]), []).append(i)
    return [grupos[r] for r in sorted(grupos, key=lambda r: (-len(grupos[r]), r))]


def caja(tris: list[tuple], idx: list[int]) -> list[list[float]]:
    pts = [v for i in idx for v in tris[i][1:]]
    return [[round(min(p[k] for p in pts), 1) for k in range(3)], [round(max(p[k] for p in pts), 1) for k in range(3)]]


def main() -> None:
    if sys.argv[1] == "--bbox":
        tris = leer_stl(Path(sys.argv[2]))
        for i, g in enumerate(componentes(tris)):
            print(i, len(g), caja(tris, g))
        return
    import yaml  # en el contenedor viene de python3-yaml

    carpeta, ruta = Path(sys.argv[1]), Path(sys.argv[2])
    ens = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    piezas = dict(ens.get("piezas") or {})
    for sub in ens.get("subensambles", []):  # ensamble/<sub>.yaml, como en generar_urdf.py
        piezas.update(yaml.safe_load((ruta.parent / "ensamble" / f"{sub}.yaml").read_text(encoding="utf-8"))["piezas"])
    pedidas: dict[str, dict[int, list]] = {}
    for p in piezas.values():
        if p.get("componente") is not None and p.get("usar", True):
            pedidas.setdefault(p["stl"], {})[p["componente"]] = p.get("bbox_stl_mm")
    for stl, comps in sorted(pedidas.items()):
        tris = leer_stl(carpeta / stl)
        grupos = componentes(tris)
        for ci, bbox in sorted(comps.items()):
            if bbox and caja(tris, grupos[ci]) != bbox:  # si inmoov.fr cambia la STL, se nota aquí
                raise SystemExit(f"{stl} componente {ci}: caja {caja(tris, grupos[ci])} no calza con {bbox}")
            salida = carpeta / f"{stl[:-4]}-c{ci}.stl"
            escribir_stl(salida, [tris[i] for i in grupos[ci]], salida.name)
        print(f"{stl}: {len(grupos)} componentes, escritas {sorted(comps)}")


if __name__ == "__main__":
    main()
