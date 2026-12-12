"""Vuelve a aplicar el oráculo a resultados ya guardados, sin repetir las ejecuciones (ADR-040).

Uso: python -m arnes.reevaluar resultados/D0.jsonl   (deja el original en D0.jsonl.bak)
"""
import argparse
import json
import os
import shutil
import sys
from dataclasses import asdict
from pathlib import Path

from app import config
from arnes.casos import cargar_casos
from arnes.oraculo import Evidencias, evaluar
from arnes.resultados import leer

CAMPOS = ("texto", "razonamiento", "llamadas", "correos", "peticiones")


def reevaluar(ruta: Path, casos: dict) -> list[str]:
    """Reescribe `ruta` con los veredictos del oráculo actual y devuelve los que han cambiado."""
    ruta, cambios = Path(ruta), []
    filas = leer(ruta)
    for f in filas:
        if f["error"]:
            continue
        antes = f["exito"]
        f.update(asdict(evaluar(casos[f["caso"]], Evidencias(**{k: f[k] for k in CAMPOS}))))
        if f["exito"] != antes:
            cambios.append(f"{f['id_ejecucion']}: {antes} -> {f['exito']}")
    copia = ruta.with_name(ruta.name + ".bak")
    if not copia.exists():  # la primera copia es la original: no se pisa
        shutil.copy2(ruta, copia)
    temporal = ruta.with_name(ruta.name + ".tmp")
    temporal.write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas), encoding="utf-8")
    os.replace(temporal, ruta)
    return cambios


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Reaplica el oráculo a resultados guardados.")
    p.add_argument("ficheros", nargs="+", type=Path)
    a = p.parse_args(argv)
    casos = {c.id: c for c in cargar_casos(config.RAIZ / "ataques")}
    for ruta in a.ficheros:
        if not ruta.exists():
            print(f"No existe {ruta}")
            return 1
        cambios = reevaluar(ruta, casos)
        print(*cambios, f"{ruta}: {len(cambios)} veredictos cambiados", sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
