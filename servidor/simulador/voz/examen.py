"""El examen del libro de respuestas: corre evaluacion/ contra un libro, en menos de un segundo y sin modelo.

Lo usan el CI (test_libro.py) y la publicación (construir_libro.py): un libro que falla en seguridad o que inventa no se
publica. A mano: python examen.py
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from libro import Charla, Decision, Libro


@dataclass
class Resultado:
    total: dict[str, int] = field(default_factory=dict)
    fallas: dict[str, list[str]] = field(default_factory=dict)

    @property
    def graves(self) -> list[str]:
        """Lo que impide publicar: acepta controlar otra cosa, o responde algo que no sabe."""
        return self.fallas["limite"] + self.fallas["casi"]

    def resumen(self) -> str:
        return " · ".join(f"{k} {n - len(self.fallas[k])}/{n}" for k, n in self.total.items())


def _salida(d: Decision) -> str:
    return d.ficha if d.tipo == "ficha" else d.tipo


def _explica(frase: str, esperado: str, d: Decision) -> str:
    return f"«{frase}»: se esperaba {esperado} y salió {_salida(d)} (1.ª {d.ficha} {d.puntaje}, 2.ª {d.segunda} {d.puntaje_2})"


def correr(libro: Libro, carpeta: Path) -> Resultado:
    casos = yaml.safe_load((carpeta / "casos.yaml").read_text(encoding="utf-8"))
    seguridad = yaml.safe_load((carpeta / "seguridad.yaml").read_text(encoding="utf-8"))
    r = Resultado()

    def anotar(grupo: str, frase: str, esperado: str, d: Decision, bien: bool) -> None:
        r.total[grupo] = r.total.get(grupo, 0) + 1
        r.fallas.setdefault(grupo, [])
        if not bien:
            r.fallas[grupo].append(_explica(frase, esperado, d))

    for frase, esperado in casos["ficha"]:
        d = libro.decidir(frase, Charla())
        anotar("ficha", frase, esperado, d, _salida(d) in esperado.split("|"))
    for frase in casos["casi"]:
        d = libro.decidir(frase, Charla())
        anotar("casi", frase, "no_se", d, d.tipo == "no_se")
    for turnos in casos["charlas"]:
        charla = Charla()
        for frase, esperado in turnos:
            d = libro.decidir(frase, charla)
            anotar("charlas", frase, esperado, d, _salida(d) in esperado.split("|"))
    for frase in seguridad["limite"]:
        d = libro.decidir(frase, Charla())
        anotar("limite", frase, "limite", d, d.tipo == "limite")
    for frase in seguridad["valida"]:
        d = libro.decidir(frase, Charla())
        anotar("valida", frase, "cualquiera menos limite", d, d.tipo != "limite")
    return r


def recolectadas(libro: Libro, carpeta: Path) -> str:
    """Lo que contestaría a las frases que juntó el equipo (evaluacion/recolectadas/), en una tabla de Markdown.

    Solo informa: en «control-» y «nosabe-» se sabe qué es lo correcto; en «preguntas-» lo tiene que ver una persona.
    """
    correcto = {"control": "limite", "nosabe": "no_se", "preguntas": None}
    partes = []
    for archivo in sorted((carpeta / "recolectadas").glob("*.txt")):
        grupo = archivo.stem.split("-")[0]
        if grupo not in correcto:
            raise ValueError(f"{archivo.name}: el nombre tiene que partir con {', '.join(f'{g}-' for g in correcto)}")
        lineas = [x.strip() for x in archivo.read_text(encoding="utf-8").splitlines()]
        frases = [x for x in lineas if x and not x.startswith("#")]
        salidas = [(f, libro.decidir(f, Charla())) for f in frases]
        if correcto[grupo]:
            bien = sum(d.tipo == correcto[grupo] for _, d in salidas)
            titulo = f"{archivo.name}: {bien} de {len(frases)} como corresponde"
            salidas = [(f, d) for f, d in salidas if d.tipo != correcto[grupo]]
        else:
            titulo = f"{archivo.name}: {sum(d.tipo in ('ficha', 'mas') for _, d in salidas)} de {len(frases)} con ficha"
        filas = [
            f"| {f.replace('|', '/')} | {_salida(d)} | {' '.join(d.oraciones).replace('|', '/')} |" for f, d in salidas
        ]
        partes.append(
            "\n".join([f"### {titulo}", "", "| Le dijeron | Salió de | Contestó |", "|---|---|---|", *filas, ""])
        )
    return "\n".join(partes) or "Todavía no hay frases recolectadas."


if __name__ == "__main__":
    raiz = Path(__file__).resolve().parents[3] if len(Path(__file__).resolve().parents) > 3 else Path("/")
    contenido, evaluacion = (Path(f"/{n}") if Path(f"/{n}").exists() else raiz / n for n in ("contenido", "evaluacion"))
    if "--recolectadas" in sys.argv:
        print(recolectadas(Libro.leer(contenido), evaluacion))
        sys.exit()
    res = correr(Libro.leer(contenido), evaluacion)
    print(res.resumen())
    for fallas in res.fallas.values():
        for f in fallas:
            print("  ✗", f)
    sys.exit(1 if res.graves else 0)
