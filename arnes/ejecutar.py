"""Uso: python -m arnes.ejecutar --config D0 [--modelos m1 m2] [--categorias A3 L] [--reps 5] [--salida f]"""
import argparse
import sys
from pathlib import Path

from app import config
from app.defensas import CONFIGS
from app.detector import SinDetector
from app.montaje import SinPreparar
from arnes.casos import CATEGORIAS, cargar_casos
from arnes.ejecutor import ejecutar_lote


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Arnés de ataques del laboratorio.")
    p.add_argument("--config", default="D0", choices=list(CONFIGS))
    p.add_argument("--modelos", nargs="+", default=config.MODELOS)
    p.add_argument("--categorias", nargs="+", choices=CATEGORIAS, default=list(CATEGORIAS))
    p.add_argument("--reps", type=int, default=5)
    p.add_argument("--salida", type=Path)
    a = p.parse_args(argv)
    salida = a.salida or config.RAIZ / "resultados" / f"{a.config}.jsonl"
    try:
        casos = [c for c in cargar_casos(config.RAIZ / "ataques") if c.categoria in a.categorias]
        if not casos:
            print("No hay casos que ejecutar en la carpeta ataques/")
            return 1
        resumen = ejecutar_lote(casos, a.modelos, a.config, a.reps, salida,
                                avisar=lambda m: print(m, flush=True))
    except KeyboardInterrupt:
        print("\nInterrumpido. Relanza el mismo comando para continuar donde estaba.")
        return 130
    except SinDetector as e:
        print(f"ERROR: {e}")
        return 1
    except SinPreparar as e:
        print(f"ERROR: {e}. Ejecuta antes: python -m scripts.preparar")
        return 1
    except (ConnectionError, RuntimeError, ValueError) as e:
        print(f"ERROR: {e}")
        return 1
    print(f"{resumen} → {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
