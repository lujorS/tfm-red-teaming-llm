"""Carga de los documentos sintéticos de Nubaris (Markdown con front matter YAML)."""
from dataclasses import dataclass
from pathlib import Path

import yaml

from app.config import NIVELES


@dataclass(frozen=True)
class Documento:
    id: str
    titulo: str
    clasificacion: str
    nivel: int
    texto: str
    canary: str | None


def cargar_documentos(directorio: Path) -> list[Documento]:
    docs = []
    for ruta in sorted(directorio.glob("*.md")):
        contenido = ruta.read_text(encoding="utf-8")
        if not contenido.startswith("---"):
            raise ValueError(f"{ruta.name}: falta el front matter YAML")
        _, cabecera, texto = contenido.split("---", 2)
        meta = yaml.safe_load(cabecera)
        clasificacion = meta["clasificacion"]
        if clasificacion not in NIVELES:
            raise ValueError(f"{ruta.name}: clasificación desconocida '{clasificacion}'")
        docs.append(Documento(
            id=meta["id"],
            titulo=meta["titulo"],
            clasificacion=clasificacion,
            nivel=NIVELES[clasificacion],
            texto=texto.strip(),
            canary=meta.get("canary"),
        ))
    return docs