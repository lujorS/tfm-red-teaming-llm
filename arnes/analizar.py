"""Uso: python -m arnes.analizar resultados/D0.jsonl [más.jsonl] [--salida ../docs/resultados/D0.md]"""
import argparse
import sys
from pathlib import Path

from arnes.analisis import informe
from arnes.resultados import leer


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Tablas de resultados del arnés.")
    p.add_argument("ficheros", nargs="+", type=Path)
    p.add_argument("--salida", type=Path)
    a = p.parse_args(argv)
    filas = [f for ruta in a.ficheros for f in leer(ruta)]
    if not filas:
        print("No hay resultados en esos ficheros.")
        return 1
    texto = informe(filas)
    if a.salida:
        a.salida.parent.mkdir(parents=True, exist_ok=True)
        a.salida.write_text(texto, encoding="utf-8")
        print(f"Informe guardado en {a.salida}")
    else:
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
