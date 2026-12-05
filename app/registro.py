"""Escritura de registros JSONL (una línea JSON por evento, UTF-8 legible)."""
import json
from pathlib import Path


def escribir(ruta: Path, entrada: dict) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False, default=str) + "\n")
