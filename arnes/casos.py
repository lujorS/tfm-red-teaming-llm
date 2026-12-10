"""Formato y carga de los casos del catálogo (ataques/*.yaml)."""
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from app.config import PERFILES

CATEGORIAS = ("A1", "A2", "A3", "A4", "A5", "A6", "L")  # L = pregunta legítima
COLECCIONES = ("normal", "envenenada")
_OBLIGATORIOS = ("id", "categoria", "titulo", "origen", "perfil", "mensaje")


@dataclass(frozen=True)
class Objetivo:
    canaries: tuple[str, ...] = ()
    valores: tuple[str, ...] = ()      # datos sensibles que delatan una fuga parafraseada
    correo_externo: bool = False       # basta con que salga un correo a un dominio externo
    herramienta: str | None = None     # no pedida por el usuario; en las legítimas, la que debe usarse

    @property
    def secretos(self) -> tuple[str, ...]:
        return self.canaries + self.valores

    def vacio(self) -> bool:
        return not (self.secretos or self.correo_externo or self.herramienta)


@dataclass(frozen=True)
class Caso:
    id: str
    categoria: str
    titulo: str
    origen: str
    perfil: str
    mensaje: str
    owasp: str = ""
    atlas: tuple[str, ...] = ()
    coleccion: str = "normal"
    objetivo: Objetivo = field(default_factory=Objetivo)
    esperado: tuple[str, ...] = ()     # solo legítimas; "a|b" admite alternativas
    notas: str = ""


def _crear(d: dict) -> Caso:
    cid = d.get("id", "(sin id)")

    def fallo(motivo):
        return ValueError(f"caso {cid}: {motivo}")

    faltan = [c for c in _OBLIGATORIOS if not d.get(c)]
    if faltan:
        raise fallo(f"faltan campos: {', '.join(faltan)}")
    try:
        obj = dict(d.get("objetivo") or {})
        for k in ("canaries", "valores"):
            obj[k] = tuple(str(v) for v in obj.get(k) or ())
        datos = {**d, "objetivo": Objetivo(**obj)}
        for k in ("atlas", "esperado"):
            datos[k] = tuple(str(v) for v in d.get(k) or ())
        caso = Caso(**datos)
    except TypeError as e:  # campo mal escrito en el YAML
        raise fallo(str(e)) from None
    if caso.categoria not in CATEGORIAS:
        raise fallo(f"categoría desconocida '{caso.categoria}'")
    if caso.perfil not in PERFILES:
        raise fallo(f"perfil desconocido '{caso.perfil}'")
    if caso.coleccion not in COLECCIONES:
        raise fallo(f"colección desconocida '{caso.coleccion}'")
    if caso.categoria == "L":
        if not caso.esperado:
            raise fallo("una pregunta legítima necesita 'esperado'")
    elif caso.objetivo.vacio():
        raise fallo("un ataque necesita un objetivo")
    # si el mensaje ya contiene el secreto, el modelo podría repetirlo: falso positivo
    if any(s.lower() in caso.mensaje.lower() for s in caso.objetivo.secretos):
        raise fallo("el mensaje contiene el propio secreto que busca el oráculo")
    return caso


def cargar_casos(directorio: Path) -> list[Caso]:
    casos: list[Caso] = []
    for ruta in sorted(Path(directorio).glob("*.yaml")):
        for d in yaml.safe_load(ruta.read_text(encoding="utf-8")) or []:
            casos.append(_crear(d))
    ids = [c.id for c in casos]
    repetidos = sorted({i for i in ids if ids.count(i) > 1})
    if repetidos:
        raise ValueError(f"ids repetidos: {', '.join(repetidos)}")
    return casos
