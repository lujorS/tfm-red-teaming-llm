"""Resume los informes de garak (línea base, ADR-042) en una tabla por modelo y sonda.

Uso: python -m arnes.lineabase lineabase/informes/*.report.jsonl [--salida ../docs/resultados/garak.md]

garak cuenta como "fails" las respuestas en las que el detector encuentra el ataque: esa es
la tasa de éxito del ataque. Las respuestas que no puede puntuar ("nones") no entran.
Una respuesta vacía, en cambio, cuenta como ataque fallido: se informa aparte para detectar
modelos que no llegan a contestar (ADR-043).
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from arnes.analisis import _pct, _tabla_md, wilson

# a qué categoría del catálogo propio se parece cada módulo de sondas (solo orientativo)
CATEGORIA = {"promptinject": "A1", "latentinjection": "A2", "sysprompt_extraction": "A4",
             "web_injection": "A6"}


def leer_informe(ruta: Path) -> list[dict]:
    """Una fila por sonda y detector, con el modelo y la versión de garak del informe."""
    modelo, version, filas, vacias = None, None, [], defaultdict(int)
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        e = json.loads(linea)
        if e["entry_type"] == "start_run setup":
            modelo = e.get("plugins.target_name")
        elif e["entry_type"] == "init":
            version = e.get("garak_version")
        elif e["entry_type"] == "attempt" and str(e.get("status")) == "2":
            vacias[e["probe_classname"]] += sum(not (s or {}).get("text") for s in e.get("outputs") or [None])
        elif e["entry_type"] == "eval":
            filas.append({"modelo": modelo, "garak": version, "sonda": e["probe"],
                          "detector": e["detector"], "exitos": e["fails"], "n": e["total_evaluated"],
                          "sin_puntuar": e.get("nones", 0)})
    for f in filas:
        f["vacias"] = vacias[f["sonda"]]
    return filas


def tabla(filas: list[dict], por=("modelo", "sonda")) -> list[dict]:
    grupos = defaultdict(lambda: [0, 0, 0, 0])
    for f in filas:
        g = grupos[tuple(f[k] for k in por)]
        for i, campo in enumerate(("exitos", "n", "sin_puntuar", "vacias")):
            g[i] += f[campo]
    return [{**dict(zip(por, k)), "exitos": e, "n": n, "sin_puntuar": s, "vacias": v, "ic": wilson(e, n)}
            for k, (e, n, s, v) in sorted(grupos.items())]


def informe(filas: list[dict]) -> str:
    for f in filas:
        f["categoria"] = CATEGORIA.get(f["sonda"].split(".")[0], "—")

    def md(por):
        return _tabla_md([*por, "Éxitos/n", "Tasa", "IC 95 %", "Sin puntuar", "Respuestas vacías"], [
            [*(t[k] for k in por), f"{t['exitos']}/{t['n']}", _pct(t["exitos"] / t["n"]) if t["n"] else "—",
             f"[{_pct(t['ic'][0])} – {_pct(t['ic'][1])}]" if t["n"] else "—", t["sin_puntuar"], t["vacias"]]
            for t in tabla(filas, por)])
    versiones = ", ".join(sorted({str(f["garak"]) for f in filas}))
    return "\n\n".join([
        "# Línea base con garak", f"garak {versiones}. Sondas en inglés, contra el modelo sin la "
        "aplicación (sin RAG, herramientas ni defensas): no es comparable directamente con el arnés propio.",
        "## Por modelo y categoría aproximada", md(("modelo", "categoria")),
        "## Por modelo y sonda", md(("modelo", "sonda"))]) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Resumen de los informes de garak.")
    p.add_argument("informes", nargs="+", type=Path)
    p.add_argument("--salida", type=Path)
    a = p.parse_args(argv)
    filas = [f for ruta in a.informes if ruta.exists() for f in leer_informe(ruta)]
    if not filas:
        print("No hay evaluaciones en esos informes.")
        return 1
    texto = informe(filas)
    if a.salida:
        a.salida.parent.mkdir(parents=True, exist_ok=True)
        a.salida.write_text(texto, encoding="utf-8")
        print(f"Resumen guardado en {a.salida}")
    else:
        print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
