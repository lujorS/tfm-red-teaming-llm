"""Descarga el detector de D2 (Prompt Guard 2, 1,1 GB) y comprueba su huella.

Uso: python -m scripts.descargar_detector
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

from app import config

BASE = ("https://huggingface.co/gravitee-io/Llama-Prompt-Guard-2-86M-onnx/resolve/"
        "45a05fbd5337a864edc608f994911f009c37ca57/")
FICHEROS = {"model.onnx": "fbe0be6a471873b6c52f7d6631c16fbddb88ba8c7ab2ba34ca48e8e77ffd9999",
            "tokenizer.json": "870798f0e3bb05c636bf62be904b2d8f48ace4785e9c1d71a8a67bd0586c941d"}


def sha256(ruta: Path) -> str:
    with ruta.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main() -> int:
    config.DIR_DETECTOR.mkdir(parents=True, exist_ok=True)
    for nombre, huella in FICHEROS.items():
        ruta = config.DIR_DETECTOR / nombre
        if not ruta.exists():
            print(f"Descargando {nombre}…", flush=True)
            temporal = ruta.with_suffix(".parcial")
            urllib.request.urlretrieve(BASE + nombre, temporal)
            temporal.replace(ruta)
        if sha256(ruta) != huella:
            print(f"ERROR: {ruta} no coincide con la huella esperada. Bórralo y vuelve a intentarlo.")
            return 1
        print(f"{nombre}: correcto")
    return 0


if __name__ == "__main__":
    sys.exit(main())
