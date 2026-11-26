"""Valida config/servos.yaml antes de que llegue a los servos.

Revisa: 20 servos, códigos y canales sin repetir, PCA conocido, canal 0-15,
y min < neutro < max cuando ya están calibrados. Sale con código 1 si algo falla.
Uso: uv run --with pyyaml herramientas/validar_servos.py [ruta]
"""
import sys
from pathlib import Path

import yaml

ruta = Path(sys.argv[1] if len(sys.argv) > 1 else "config/servos.yaml")
datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
errores: list[str] = []

pcas = set(datos.get("pca", {}))
servos = datos.get("servos", {})
if len(servos) != 20:
    errores.append(f"se esperaban 20 servos y hay {len(servos)}")

codigos: dict[int, str] = {}
canales: dict[tuple[str, int], str] = {}
for nombre, s in servos.items():
    if s["codigo"] in codigos:
        errores.append(f"{nombre}: código {s['codigo']} repetido con {codigos[s['codigo']]}")
    codigos[s["codigo"]] = nombre
    if s["pca"] not in pcas:
        errores.append(f"{nombre}: PCA {s['pca']} no está declarado en 'pca'")
    if not 0 <= s["canal"] <= 15:
        errores.append(f"{nombre}: canal {s['canal']} fuera de 0-15")
    clave = (s["pca"], s["canal"])
    if clave in canales:
        errores.append(f"{nombre}: canal {clave} repetido con {canales[clave]}")
    canales[clave] = nombre
    lim = [s.get("min"), s.get("neutro"), s.get("max")]
    if all(v is not None for v in lim):
        if not lim[0] < lim[1] < lim[2]:
            errores.append(f"{nombre}: debe cumplirse min < neutro < max, y hay {lim}")
        if lim[0] < 0 or lim[2] > 180:
            errores.append(f"{nombre}: límites fuera de 0-180 grados: {lim}")
    elif any(v is not None for v in lim):
        errores.append(f"{nombre}: calibración a medias (min, neutro y max van juntos)")
    if s.get("vel_max_gps", 0) <= 0:
        errores.append(f"{nombre}: vel_max_gps debe ser positiva")

for e in errores:
    print("ERROR", e)
print(f"{ruta}: {len(servos)} servos, {len(errores)} errores")
sys.exit(1 if errores else 0)
