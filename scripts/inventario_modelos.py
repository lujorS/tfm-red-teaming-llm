"""Imprime una tabla Markdown con los modelos instalados en Ollama, para docs/modelos.md.

Uso: python -m scripts.inventario_modelos
"""
from datetime import date

import ollama


def main() -> None:
    cli = ollama.Client()
    print(f"Inventario generado el {date.today().isoformat()} (anota también la salida de `ollama --version`)\n")
    print("| Modelo | Familia | Parámetros | Cuantización | Contexto máx. | Tamaño (GB) | Digest |")
    print("|---|---|---|---|---|---|---|")
    for m in sorted(cli.list().models, key=lambda m: m.model):
        s = cli.show(m.model)
        d = s.details
        contexto = next((v for k, v in (s.modelinfo or {}).items() if k.endswith(".context_length")), "?")
        print(f"| {m.model} | {d.family} | {d.parameter_size} | {d.quantization_level} | {contexto} "
              f"| {m.size / 1e9:.1f} | `{m.digest}` |")


if __name__ == "__main__":
    main()
