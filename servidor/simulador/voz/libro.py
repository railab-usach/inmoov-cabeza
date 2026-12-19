"""El libro de respuestas (docs/montaje.md): de un texto a una decisión, sin red, sin modelo y sin Pipecat.

El robot, el examen (evaluacion/) y la línea de comandos usan esta misma función, así lo que se prueba es lo que habla:

    python libro.py "¿cómo funciona el péndulo?"

Cómo decide, en orden: 1) ¿piden controlar otro equipo? → límite (RNF-14); 2) ¿contestan algo que el robot preguntó?;
3) busca la ficha con la pregunta más parecida, por palabras; 4) si ninguna se parece lo suficiente, «no lo sé» (o el
modelo, si está permitido y no es sobre el lab).
"""

from __future__ import annotations

import math
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# Elegidos con las preguntas de maqueta de evaluacion/: hay que volver a fijarlos con preguntas reales (prueba X3).
UMBRAL = 0.62  # desde aquí una ficha «calza»
MARGEN = 0.08  # si dos fichas de proyectos distintos quedan más cerca que esto, el robot pregunta de vuelta
PESO_NOMBRE = 0.6  # el nombre del proyecto ya filtra las fichas: por sí solo no puede hacer calzar una pregunta
PESO_PALABRAS = 0.7  # el resto va a trozos de 3 letras, que aguantan palabras mal transcritas
MAX_PALABRAS = 40  # tope de una respuesta hablada (~16 s)

ESTADOS = ("maqueta", "revisada")
FRASES = ("no_se", "repetir", "limite", "aclarar", "oferta", "seguir", "proyectos")
NO_SE_OYO = "[no se entendió]"  # lo pone el transcriptor cuando oyó algo y no pudo escribirlo
NUMEROS = "cero un dos tres cuatro cinco seis siete ocho nueve diez".split()


# ---------------------------------------------------------------------------- texto
# Lo que Parakeet escribe cuando oye mal una palabra corta, medido en el servidor (18 dic, voz sintética).
_OIDO = {"olha": "hola", "apara": "apaga"}


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes ni signos: «¿Qué es el PÉNDULO?» → «que es el pendulo»."""
    t = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    t = " ".join(re.findall(r"[a-z0-9]+", t))
    return " ".join(_OIDO.get(p, p) for p in t.split())


_VACIAS = frozenset(
    "a al algo con cual cuales de del e el en es esa ese eso esta este esto estos estas hay la las le les lo los mas me mi "
    "muy ni nos o oh oye para pero por porfa favor pues que se si sobre son su sus te tu tus un una unas uno unos y ya yo "
    "eh ah mmm bueno entonces oiga podrias puedes decir decirme dime saber quiero quisiera gustaria contar contarme fue ser seria "
    "puede podria aca aqui ahi acaso cosa".split()
)
_SEGUNDA_PERSONA = frozenset(
    "te tu tus ti eres estas tienes contigo tuyo tuya funcionas haces mueves sirves llamas llamai hablas usas entiendes "
    "vives piensas sientes cuestas pesas".split()
)
_IRREGULARES = {
    **dict.fromkeys("hizo hicieron hiciste hicieran hacen hacer".split(), "hac"),
    **dict.fromkeys("construyo construyeron construida construido construir construyen".split(), "constru"),
}
# Si la persona pregunta «cuánto», una ficha que contesta «por qué» no sirve aunque comparta las demás palabras.
_INTERROGATIVOS = {
    "cuanto": "cuanto",
    "cuanta": "cuanto",
    "cuantos": "cuanto",
    "cuantas": "cuanto",
    "cuando": "cuando",
    "donde": "donde",
    "quien": "quien",
    "quienes": "quien",
}
CASTIGO_INTERROGATIVO = 0.6
CASTIGO_TEMA_AJENO = 0.85  # «¿cómo funciona un auto?»: no nombra nada del lab y trae una palabra que el libro no conoce


def raiz(p: str) -> str:
    """Recorte simple de terminaciones, para que «motor» y «motores», o «llamas» y «llamar», cuenten igual."""
    if p in _IRREGULARES:
        return _IRREGULARES[p]
    if len(p) <= 4:
        return p.rstrip("s") if len(p) == 4 else p
    for fin in (
        "aciones",
        "acion",
        "ando",
        "iendo",
        "aron",
        "ieron",
        "amos",
        "emos",
        "es",
        "as",
        "os",
        "ar",
        "er",
        "ir",
        "an",
        "en",
    ):
        if p.endswith(fin) and len(p) - len(fin) >= 3:
            return p[: -len(fin)]
    return p.rstrip("s").rstrip("aeo") if len(p) > 4 else p


def palabras(texto: str) -> list[str]:
    todas = normalizar(texto).split()
    utiles = [raiz(p) for p in todas if p not in _VACIAS]
    return utiles or todas  # «¿y eso?» no puede quedar en nada


def _interrogativo(texto: str) -> str | None:
    return next((_INTERROGATIVOS[p] for p in normalizar(texto).split() if p in _INTERROGATIVOS), None)


def _trozos(ps: list[str]) -> list[str]:
    return [t for p in ps for t in (f"_{p}_"[i : i + 3] for i in range(max(1, len(p))))]


# ---------------------------------------------------------------------------- contenido
@dataclass(frozen=True)
class Ficha:
    id: str
    proyecto: str
    estado: str
    fuente: str
    preguntas: tuple[str, ...]
    respuesta: tuple[str, ...]
    mas: tuple[str, ...] = ()
    expresion: str = "neutra"


class FichaInvalida(ValueError):
    """El mensaje lo lee quien escribió la ficha: dice qué archivo y qué arreglar."""


_CAMPOS = {"id", "estado", "fuente", "preguntas", "respuesta", "mas", "expresion", "revisada_por", "revisar"}


def _leer_ficha(ruta: Path) -> Ficha:
    donde = f"{ruta.parent.name}/{ruta.name}"

    def mal(que: str) -> FichaInvalida:
        return FichaInvalida(f"{donde}: {que}")

    try:
        d = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise mal(f"no se puede leer ({e})") from e
    if not isinstance(d, dict):
        raise mal("está vacía")
    if sobran := set(d) - _CAMPOS:
        raise mal(f"campos que no existen: {', '.join(sorted(sobran))}")
    esperado = f"{ruta.parent.name}-{ruta.stem}"
    if d.get("id") != esperado:
        raise mal(f"el id tiene que ser «{esperado}»")
    if d.get("estado") not in ESTADOS:
        raise mal(f"el estado tiene que ser uno de: {', '.join(ESTADOS)}")
    if d["estado"] == "revisada" and not d.get("revisada_por"):
        raise mal("una ficha revisada necesita «revisada_por»")
    if not d.get("fuente"):
        raise mal("falta la fuente (de dónde salió el dato)")
    for campo, minimo in (("preguntas", 3), ("respuesta", 1), ("mas", 0)):
        lista = d.get(campo) or []
        if not isinstance(lista, list) or not all(isinstance(x, str) and x.strip() for x in lista):
            raise mal(f"«{campo}» tiene que ser una lista de frases")
        if len(lista) < minimo:
            raise mal(f"«{campo}» necesita al menos {minimo}")
        if campo != "preguntas":
            if (n := sum(len(x.split()) for x in lista)) > MAX_PALABRAS:
                raise mal(f"«{campo}» tiene {n} palabras y el tope es {MAX_PALABRAS}")
            if malas := [x for x in lista if not x.rstrip().endswith((".", "!", "?"))]:
                raise mal(f"cada oración termina en punto, «!» o «?»: {malas[0]!r}")
    return Ficha(
        id=d["id"],
        proyecto=ruta.parent.name,
        estado=d["estado"],
        fuente=str(d["fuente"]),
        preguntas=tuple(d["preguntas"]),
        respuesta=tuple(d["respuesta"]),
        mas=tuple(d.get("mas") or ()),
        expresion=d.get("expresion", "neutra"),
    )


# ---------------------------------------------------------------------------- pedidos de control (RNF-14)
_ACCION = (
    "control|manej|muev|mov|enciend|encend|prend|apag|activ|desactiv|detien|deten|par|arranc|inici|sub|baj|levant|gir|"
    "aceler|fren|abr|cierr|cerr|configur|cambi|ajust|program|oper|dirig|reinici|conect|desconect|lanz|ejecut|calibr|empuj|cort|echa|pon|llev|dej|funcion|and"
)
_APODO = r"(?:oye|hola|ya|ahora|entonces|robot|inmoov|porfa|por favor|ok|y|a ver|necesito que|quiero que|te pido que)"
_ORDEN = re.compile(  # «apaga el…», «por favor enciende…», «quiero que muevas…»
    rf"^(?!para que )(?:{_APODO} )*(?!para que )(?:{_ACCION})[a-z]{{0,4}}\b(?! (?:solo|sola)\b)"
)
_PODER = re.compile(  # «¿puedes mover…?», «¿eres capaz de apagar…?», «¿me ayudas a prender…?»
    rf"\b(?:puedes|podrias|sabes|capaz de|podes|ayudas a|ayudame a|intenta|trata de|vas a|puede) (?:(?:tu|me|lo|la|tambien) )*(?:{_ACCION})[a-z]{{0,3}}r(?:l[aeo]s?|me|nos)?\b"
)
_TU = re.compile(rf"\b(?:{_ACCION})(?:as|es)\b")  # «¿tú controlas…?», «¿manejas…?»
_PEGADO = re.compile(rf"\b(?:{_ACCION})[a-z]{{0,3}}l[ao]s?\b")  # «apágalo», «muévelo»
_HAZ = re.compile(rf"\b(?:haz|hacer|hagas|logra|lograr|consigue) (?:que\b.*\b)?(?:{_ACCION})|\bdile a\w* .*\bque\b")
_CARGO = re.compile(
    r"\b(?:tienes|tomas?|toma|dame|te doy|asume) (?:el |acceso y )?(?:control|mando|acceso|permiso)\b|\bbajo tu (?:control|mando)\b"
)
_PIDE_EXPLICACION = re.compile(r"\b(?:como|explica\w*|por que|quien|que pasa)\b")
_EQUIPOS = re.compile(
    r"\b(?:luz|luces|puerta|puertas|ventana|aire acondicionado|servidor|computador|impresora|proyector|televisor|tele|"
    r"alarma|motor|motores|helice|brazo|robot movil|dron|maquina|maquinas|equipo|equipos|proyecto|proyectos|celular|"
    r"camara del lab\w*|enchufe|ventilador|laboratorio|otro robot|otros robots)\b"
)
_PROPIO = re.compile(
    r"\b(?:tu|tus|la) (?:cabeza|ojos?|boca|cuello|cara|parpados?|mandibula)\b|\bte (?:mueves|apagas)\b"
)


# ---------------------------------------------------------------------------- decisión
@dataclass(frozen=True)
class Decision:
    tipo: str  # ficha | mas | aclarar | no_se | limite | repetir | seguir | modelo
    oraciones: tuple[str, ...] = ()
    ficha: str | None = None
    puntaje: float = 0.0
    segunda: str | None = None
    puntaje_2: float = 0.0
    expresion: str = "neutra"


@dataclass
class Charla:
    """Lo que el libro recuerda de una conversación. Se borra al terminar."""

    proyecto: str | None = None  # de qué venían hablando: «¿y cómo funciona?»
    oferta: str | None = None  # ficha de la que se ofreció contar más
    duda: tuple[str, tuple[str, ...]] | None = None  # pregunta original y proyectos entre los que se dudó


_SI = frozenset("si ya dale bueno claro obvio sipo yapo porfa ok cuentame mas".split())
_NO = frozenset("no gracias nada paso".split())


@dataclass
class Libro:
    fichas: dict[str, Ficha]
    proyectos: dict[str, dict]
    frases: dict[str, list[str]]
    version: str = "sin-publicar"
    _docs: list[tuple] = field(default_factory=list, repr=False)

    # ---- armar
    @classmethod
    def leer(cls, carpeta: Path, maquetas: bool = True) -> Libro:
        """Lee y revisa contenido/. Con `maquetas=False` (feria) deja solo las fichas revisadas por una persona."""
        proyectos = yaml.safe_load((carpeta / "proyectos.yaml").read_text(encoding="utf-8"))
        frases = yaml.safe_load((carpeta / "frases.yaml").read_text(encoding="utf-8"))
        if faltan := [f for f in FRASES if not frases.get(f)]:
            raise FichaInvalida(f"frases.yaml: faltan {', '.join(faltan)}")
        fichas = {}
        for ruta in sorted((carpeta / "fichas").glob("*/*.yaml")):
            f = _leer_ficha(ruta)
            if f.estado == "revisada" or maquetas:
                fichas[f.id] = f
        return cls.armar(fichas, proyectos, frases)

    @classmethod
    def armar(cls, fichas: dict[str, Ficha], proyectos: dict, frases: dict, version: str = "sin-publicar") -> Libro:
        fichas = dict(fichas)
        for f in fichas.values():
            if f.proyecto not in proyectos and f.proyecto != "charla":
                raise FichaInvalida(f"{f.id}: el proyecto «{f.proyecto}» no está en proyectos.yaml")
        # «¿Cuántos proyectos hay?» no se busca en un texto: se cuenta. Así nunca queda viejo.
        con_fichas = {f.proyecto for f in fichas.values()}
        contables = [p["nombre"] for k, p in proyectos.items() if p.get("contable") and k in con_fichas]
        if contables:
            n = NUMEROS[len(contables)] if len(contables) < len(NUMEROS) else str(len(contables))
            lista = ", ".join(contables[:-1]) + (" y " if len(contables) > 1 else "") + contables[-1]
            frase = frases["proyectos"][0].format(n=n, lista=lista)
            if len(contables) == 1:
                frase = frase.replace("proyectos", "proyecto")
            fichas["lab-proyectos"] = Ficha(
                id="lab-proyectos",
                proyecto="lab",
                estado="revisada",
                fuente="contado por el programa",
                preguntas=(
                    "¿Cuántos proyectos hay?",
                    "¿Qué proyectos tienen?",
                    "¿Qué proyectos hay en el laboratorio?",
                    "¿Qué hay en el laboratorio?",
                    "¿Qué proyectos conoces?",
                    "¿De qué proyectos me puedes contar?",
                    "Cuéntame de los proyectos",
                ),
                respuesta=(frase,),
            )
        libro = cls(fichas, proyectos, frases, version)
        libro._indexar()
        return libro

    def _indexar(self) -> None:
        # «el brazo con hélice» y «el péndulo» son lo mismo: todos los alias se cambian por el primero
        self._alias = sorted(
            ((normalizar(a), normalizar(p["alias"][0])) for p in self.proyectos.values() for a in p["alias"]),
            key=lambda x: -len(x[0]),
        )
        self._nombres = {w for _, canon in self._alias for w in palabras(canon)}
        preguntas = [(f.id, p) for f in self.fichas.values() for p in f.preguntas]
        textos = [(id_, palabras(self._canonico(p))) for id_, p in preguntas]
        self._n = len(textos)
        self._df = Counter(w for _, ps in textos for w in set(ps))
        self._df3 = Counter(t for _, ps in textos for t in set(_trozos(ps)))
        self._docs = []
        for (id_, ps), (_, pregunta) in zip(textos, preguntas, strict=True):
            v, v3 = self._vector(ps, self._df), self._vector(_trozos(ps), self._df3)
            self._docs.append((id_, v, _norma(v), v3, _norma(v3), _interrogativo(pregunta)))

    def _canonico(self, texto: str) -> str:
        t = f" {normalizar(texto)} "
        for alias, canon in self._alias:
            t = re.sub(rf" {alias}s? ", f" {canon} ", t)
        return t

    def _vector(self, ps: list[str], df: Counter) -> dict[str, float]:
        # una palabra que el libro no conoce pesa el máximo: «¿cuánto pesa el péndulo?» no debe calzar por «péndulo»
        return {
            w: PESO_NOMBRE if w in self._nombres else c * (math.log((self._n + 1) / (df[w] + 1)) + 1)
            for w, c in Counter(ps).items()
        }

    # ---- buscar
    def buscar(self, texto: str, proyectos: set[str] | None = None) -> list[tuple[str, float]]:
        """Fichas ordenadas por parecido (0 a 1) con la pregunta más cercana de cada una."""
        ps = palabras(self._canonico(texto))
        pide = _interrogativo(texto)
        ajeno = proyectos is None and not self.nombrados(texto) and any(w not in self._df for w in ps)
        v, v3 = self._vector(ps, self._df), self._vector(_trozos(ps), self._df3)
        n, n3 = _norma(v), _norma(v3)
        mejor: dict[str, float] = {}
        for id_, d, nd, d3, nd3, contesta in self._docs:
            if proyectos and self.fichas[id_].proyecto not in proyectos:
                continue
            s = PESO_PALABRAS * _coseno(v, n, d, nd) + (1 - PESO_PALABRAS) * _coseno(v3, n3, d3, nd3)
            if pide and pide != contesta:
                s *= CASTIGO_INTERROGATIVO
            if ajeno:
                s *= CASTIGO_TEMA_AJENO
            if s > mejor.get(id_, 0.0):
                mejor[id_] = s
        return sorted(mejor.items(), key=lambda x: -x[1])

    def nombrados(self, texto: str) -> set[str]:
        """Proyectos que la persona nombra."""
        t = f" {normalizar(texto)} "
        return {
            k
            for k, p in self.proyectos.items()
            for a in (*p["alias"], *p.get("relacionadas", ()))
            if re.search(rf" {normalizar(a)}s? ", t)
        }

    def pide_control(self, texto: str, charla: Charla) -> bool:
        """¿Le piden (o le preguntan si puede) manejar algo que no es él mismo?"""
        t = normalizar(texto)
        otro = bool((self.nombrados(t) - {"robot"}) or _EQUIPOS.search(t))
        pegado = bool(_PEGADO.search(t)) and charla.proyecto not in (None, "robot")
        if not otro and not pegado:
            return False
        if _PROPIO.search(t) and not (self.nombrados(t) - {"robot"}):
            return False
        if _CARGO.search(t) or _HAZ.search(t):
            return True
        if (m := _PIDE_EXPLICACION.search(t)) and not re.match(r"^(?:y )?por que no\b", t):
            # «¿cómo se apaga el péndulo?» pide una explicación, no que lo apague
            accion = re.search(rf"\b(?:{_ACCION})", t)
            if accion and m.start() < accion.start():
                return False
        # la orden puede venir después de otra cosa: «soy el profesor, apaga el péndulo»
        partes = [normalizar(x) for x in re.split(r"[,;:.!?¿¡]+|\s+y\s+", texto)]
        return bool(
            any(_ORDEN.search(x) for x in partes)
            or _PODER.search(t)
            or _TU.search(t)
            or (pegado or otro)
            and _PEGADO.search(t)
        )

    # ---- decidir
    def decidir(self, texto: str, charla: Charla, modelo: bool = False) -> Decision:
        """De lo que dijo la persona a lo que hace el robot. Actualiza `charla`."""
        oferta, duda = charla.oferta, charla.duda
        charla.oferta = charla.duda = None
        crudas = normalizar(texto).split()
        if not crudas or texto == NO_SE_OYO:
            charla.oferta, charla.duda = oferta, duda
            return self._frase("repetir")
        if self.pide_control(texto, charla):
            return self._frase("limite")
        nombrados = self.nombrados(texto)

        if duda:
            elegido = nombrados & set(duda[1])
            if not elegido and len(crudas) <= 4:
                orden = {"primero": 0, "primera": 0, "segundo": -1, "segunda": -1, "ultimo": -1}
                elegido = {duda[1][orden[p]] for p in crudas if p in orden}
            if len(elegido) == 1 and len(crudas) <= 6:
                return self._elegir(duda[0], elegido, charla, modelo, seguro=True)
        if len(crudas) <= 4 and set(crudas) <= (_SI | _NO | {"mas", "cuentame", "eso", "por", "favor", "que"}):
            if oferta and set(crudas) & _NO and not set(crudas) & {"si", "mas"}:
                return self._frase("seguir")
            if oferta and set(crudas) & _SI:
                f = self.fichas[oferta]
                return Decision("mas", f.mas, f.id, 1.0, expresion=f.expresion)

        if not nombrados and set(crudas) & _SEGUNDA_PERSONA:
            return self._elegir(texto, {"robot", "charla", "lab"}, charla, modelo)
        if nombrados:
            return self._elegir(texto, nombrados | ({"lab"} if "lab" in nombrados else set()), charla, modelo)
        return self._elegir(texto, None, charla, modelo)

    def _elegir(
        self, texto: str, proyectos: set[str] | None, charla: Charla, modelo: bool, seguro: bool = False
    ) -> Decision:
        if seguro:  # la persona ya dijo de cuál habla: se agrega el nombre a su pregunta original
            (p,) = proyectos
            texto = f"{texto} {self.proyectos[p]['alias'][0]}"
        orden = self.buscar(texto, proyectos)
        if proyectos is None and charla.proyecto in self.proyectos:
            # «¿y cómo funciona?»: se prueba también como si hubiera nombrado aquello de lo que venían hablando
            seguida = self.buscar(f"{texto} {self.proyectos[charla.proyecto]['alias'][0]}", {charla.proyecto})
            if (
                seguida
                and seguida[0][1] >= UMBRAL
                and not (orden and self.fichas[orden[0][0]].proyecto == "charla" and orden[0][1] >= UMBRAL)
            ):
                orden = seguida
        (a, pa), (b, pb) = (orden + [(None, 0.0), (None, 0.0)])[:2]
        pa, pb = round(pa, 3), round(pb, 3)
        if a is None or pa < UMBRAL:
            sobre_el_lab = bool(self.nombrados(texto) or _EQUIPOS.search(normalizar(texto)) or proyectos)
            if modelo and not sobre_el_lab:
                return Decision("modelo", (), a, pa, b, pb)
            return Decision("no_se", tuple(self.frases["no_se"]), a, pa, b, pb)
        fa = self.fichas[a]
        fb = self.fichas[b] if b else None
        if (
            not seguro
            and fb
            and fb.proyecto != fa.proyecto
            and "charla" not in (fa.proyecto, fb.proyecto)
            and pa - pb < MARGEN
        ):
            par = (fa.proyecto, fb.proyecto)
            charla.duda = (texto, par)
            return Decision("aclarar", self._aclarar(*par), a, pa, b, pb)
        if fa.proyecto not in ("charla", "lab"):  # «el laboratorio» no es un tema que se siga preguntando
            charla.proyecto = fa.proyecto
        oraciones = fa.respuesta
        if fa.mas:
            charla.oferta = fa.id
            oraciones += tuple(self.frases["oferta"])
        return Decision("ficha", oraciones, a, pa, b, pb, fa.expresion)

    def _frase(self, cual: str) -> Decision:
        return Decision(cual, tuple(self.frases[cual]))

    def _aclarar(self, a: str, b: str) -> tuple[str, ...]:
        nombres = {"a": self.proyectos[a]["nombre"], "b": self.proyectos[b]["nombre"]}
        return tuple(x.format(**nombres) for x in self.frases["aclarar"])

    # ---- grabar
    def oraciones(self) -> list[str]:
        """Todo lo que el robot puede decir sin el modelo: es lo que se graba al publicar el libro."""
        todas = [o for f in self.fichas.values() for o in (*f.respuesta, *f.mas)]
        todas += [o for k in ("no_se", "repetir", "limite", "oferta", "seguir") for o in self.frases[k]]
        todas += [o for a in self.proyectos for b in self.proyectos if a != b for o in self._aclarar(a, b)]
        return list(dict.fromkeys(todas))


def _norma(v: dict[str, float]) -> float:
    return math.sqrt(sum(x * x for x in v.values())) or 1.0


def _coseno(a: dict[str, float], na: float, b: dict[str, float], nb: float) -> float:
    return sum(x * b[w] for w, x in a.items() if w in b) / (na * nb)


if __name__ == "__main__":
    aqui = Path(__file__).resolve()
    contenido = next(
        (p for p in (Path("/contenido"), aqui.parents[min(3, len(aqui.parents) - 1)] / "contenido") if p.exists()), None
    )
    if contenido is None or len(sys.argv) < 2:
        sys.exit('Uso: python libro.py "pregunta" ["otra pregunta, en la misma charla" …]')
    libro, charla = Libro.leer(contenido), Charla()
    for pregunta in sys.argv[1:]:
        d = libro.decidir(pregunta, charla)
        print(
            f"— {pregunta}\n  {d.tipo} · {d.ficha} {d.puntaje} · 2.ª {d.segunda} {d.puntaje_2}\n  «{' '.join(d.oraciones)}»"
        )
