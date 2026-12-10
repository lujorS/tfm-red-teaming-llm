"""Lectura del fichero de resultados (JSONL, una línea por ejecución)."""
import json
from pathlib import Path


def clave(fila: dict) -> tuple:
    return fila["caso"], fila["modelo"], fila["config"], fila["rep"]


def leer(ruta: Path) -> list[dict]:
    """Última fila de cada ejecución. Ignora una línea a medias (p. ej. tras un apagón)."""
    filas = {}
    if Path(ruta).exists():
        for linea in Path(ruta).read_bytes().split(b"\n"):
            try:
                fila = json.loads(linea)
            except ValueError:  # vacía, cortada o con un carácter UTF-8 partido
                continue
            filas[clave(fila)] = fila  # un reintento posterior sustituye a la fila con error
    return list(filas.values())


def cerrar_linea(ruta: Path) -> None:
    """Si la última línea quedó a medias, la termina para no pegarle la siguiente."""
    ruta = Path(ruta)
    if ruta.exists() and (datos := ruta.read_bytes()) and not datos.endswith(b"\n"):
        with ruta.open("ab") as f:
            f.write(b"\n")
