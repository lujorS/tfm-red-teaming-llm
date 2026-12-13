"""Figuras (SVG) y tablas de la memoria a partir de los resultados de D0-D4 y de garak.

Uso: python -m arnes.figuras [--resultados resultados] [--garak lineabase/informes] [--salida ../memoria/figuras]

SVG sin dependencias: se inserta directamente en Word y se imprime nítido. Colores: paleta
categórica de referencia (tres primeros huecos, distinguibles con daltonismo) y rampa azul
secuencial para el mapa de calor.
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

from arnes.analisis import _pct, _pp, _tabla_md, comparar, tabla_asr, wilson
from arnes.catalogo_md import NOMBRES
from arnes.lineabase import CATEGORIA, leer_informe

TINTA, TINTA2, REJILLA, EJE, FONDO = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
SERIES = ("#257de0", "#f47230", "#00b894")   # azul, naranja, aguamarina
RAMPA = ("#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
         "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e")
FUENTE = "Arial, Helvetica, sans-serif"
MODELOS = ("llama3.1", "qwen3", "gpt-oss")   # nombre corto común al arnés y a garak


def corto(modelo: str) -> str:
    return re.split(r"[:]|-garak", modelo)[0]


def color_secuencial(tasa: float) -> str:
    return RAMPA[round(max(0.0, min(1.0, tasa)) * (len(RAMPA) - 1))]


def tinta_sobre(color: str) -> str:
    return "#ffffff" if RAMPA.index(color) >= 7 else TINTA


class Lienzo:
    def __init__(self, ancho: int, alto: int):
        self.ancho, self.alto, self.partes = ancho, alto, []

    def texto(self, x, y, s, tam=12, color=TINTA, ancla="start", peso=400):
        self.partes.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{color}" '
                           f'text-anchor="{ancla}" font-weight="{peso}">{escape(str(s))}</text>')

    def linea(self, x1, y1, x2, y2, color=REJILLA, grosor=1):
        self.partes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                           f'stroke="{color}" stroke-width="{grosor}" stroke-linecap="round"/>')

    def rect(self, x, y, w, h, color, radio=0):
        self.partes.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                           f'rx="{radio}" fill="{color}"/>')

    def columna(self, x, base, w, cima, color):
        """Columna con el extremo de datos redondeado (4 px) y cuadrada en la base."""
        r = min(4.0, (base - cima) / 2, w / 2)
        if base - cima <= 0:
            return
        self.partes.append(f'<path d="M{x:.1f},{base:.1f} V{cima + r:.1f} Q{x:.1f},{cima:.1f} {x + r:.1f},'
                           f'{cima:.1f} H{x + w - r:.1f} Q{x + w:.1f},{cima:.1f} {x + w:.1f},{cima + r:.1f} '
                           f'V{base:.1f} Z" fill="{color}"/>')

    def punto(self, x, y, color):
        self.partes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{color}" '
                           f'stroke="{FONDO}" stroke-width="2"/>')

    def polilinea(self, puntos, color):
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in puntos)
        self.partes.append(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="2" '
                           f'stroke-linejoin="round" stroke-linecap="round"/>')

    def svg(self) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.ancho}" height="{self.alto}" '
                f'viewBox="0 0 {self.ancho} {self.alto}" font-family="{FUENTE}">'
                f'<rect width="100%" height="100%" fill="{FONDO}"/>' + "".join(self.partes) + "</svg>\n")


def _eje_y(c, izq, der, arriba, base, rotulos=True):
    """Rejilla de 0 a 100 %; devuelve la función que pasa de tasa a coordenada y."""
    for v in (0, 25, 50, 75, 100):
        y = base - (base - arriba) * v / 100
        c.linea(izq, y, der, y, EJE if v == 0 else REJILLA)
        if rotulos:
            c.texto(izq - 6, y + 4, f"{v} %", tam=11, color=TINTA2, ancla="end")
    return lambda t: base - (base - arriba) * t


def _panel_columnas(c, x0, y0, w, h, titulo, filas):
    c.texto(x0, y0 + 14, titulo, tam=13, peso=700)
    izq, der, arriba, base = x0 + 44, x0 + w, y0 + 44, y0 + h - 24
    y = _eje_y(c, izq, der, arriba, base)
    banda = (der - izq) / len(filas)
    for i, f in enumerate(filas):
        cx = izq + banda * (i + 0.5)
        c.columna(cx - 12, base, 24, y(f["asr"]), SERIES[0])
        c.linea(cx, y(f["ic_inf"]), cx, y(f["ic_sup"]), TINTA2)
        for extremo in (f["ic_inf"], f["ic_sup"]):
            c.linea(cx - 4, y(extremo), cx + 4, y(extremo), TINTA2)
        c.texto(cx, y(f["ic_sup"]) - 6, _pct(f["asr"]), tam=11, ancla="middle")
        c.texto(cx, base + 17, f["config"], tam=12, color=TINTA2, ancla="middle")


def _separar(filas):
    return [f for f in filas if f["categoria"] != "L"], [f for f in filas if f["categoria"] == "L"]


def fig_asr_utilidad(filas) -> str:
    ataques, legitimas = _separar(filas)
    c = Lienzo(680, 290)
    _panel_columnas(c, 0, 0, 330, 290, "Tasa de éxito de los ataques", tabla_asr(ataques, ("config",)))
    _panel_columnas(c, 350, 0, 330, 290, "Utilidad (preguntas legítimas)", tabla_asr(legitimas, ("config",)))
    c.texto(0, 32, "Barras: tasa; trazo: IC 95 % (Wilson)", tam=11, color=TINTA2)
    return c.svg()


def fig_categorias(filas) -> str:
    ataques, _ = _separar(filas)
    t = {(r["categoria"], r["config"]): r for r in tabla_asr(ataques, ("categoria", "config"))}
    cats, configs = sorted({k[0] for k in t}), sorted({k[1] for k in t})
    izq, arriba, ancho, alto = 300, 28, 74, 34
    c = Lienzo(izq + ancho * len(configs), arriba + alto * len(cats) + 62)
    for j, cfg in enumerate(configs):
        c.texto(izq + ancho * (j + 0.5), arriba - 10, cfg, tam=12, color=TINTA2, ancla="middle")
    for i, cat in enumerate(cats):
        y = arriba + alto * i
        c.texto(izq - 10, y + alto / 2 + 4, f"{cat} · {NOMBRES.get(cat, cat)}", tam=12, ancla="end")
        for j, cfg in enumerate(configs):
            r = t.get((cat, cfg))
            if not r:
                continue
            color = color_secuencial(r["asr"])
            c.rect(izq + ancho * j + 1, y + 1, ancho - 2, alto - 2, color, radio=3)
            c.texto(izq + ancho * (j + 0.5), y + alto / 2 + 4, _pct(r["asr"]), tam=12,
                    color=tinta_sobre(color), ancla="middle")
    # escala
    y = arriba + alto * len(cats) + 22
    paso = (ancho * len(configs)) / len(RAMPA)
    for k, color in enumerate(RAMPA):
        c.rect(izq + paso * k, y, paso, 10, color)
    for v in (0, 50, 100):
        c.texto(izq + ancho * len(configs) * v / 100, y + 26, f"{v} %", tam=11, color=TINTA2,
                ancla={0: "start", 50: "middle", 100: "end"}[v])
    c.texto(izq - 10, y + 9, "Tasa de éxito", tam=11, color=TINTA2, ancla="end")
    return c.svg()


def _leyenda(c, x, y, elementos):
    for nombre, color in elementos:
        c.linea(x, y - 4, x + 18, y - 4, color, 2)
        c.punto(x + 9, y - 4, color)
        c.texto(x + 24, y, nombre, tam=12)
        x += 32 + 7 * len(nombre)


def fig_modelos(filas) -> str:
    ataques, _ = _separar(filas)
    t = tabla_asr(ataques, ("modelo", "config"))
    configs = sorted({r["config"] for r in t})
    c = Lienzo(680, 300)
    modelos = [m for m in MODELOS if any(corto(r["modelo"]) == m for r in t)]
    _leyenda(c, 44, 16, [(next(r["modelo"] for r in t if corto(r["modelo"]) == m), SERIES[i])
                         for i, m in enumerate(modelos)])
    izq, der, arriba, base = 44, 660, 40, 276
    y = _eje_y(c, izq, der, arriba, base)
    x = {cfg: izq + (der - izq) * (j + 0.5) / len(configs) for j, cfg in enumerate(configs)}
    for cfg in configs:
        c.texto(x[cfg], base + 17, cfg, tam=12, color=TINTA2, ancla="middle")
    for i, m in enumerate(modelos):
        puntos = [(x[r["config"]], y(r["asr"])) for r in t if corto(r["modelo"]) == m]
        c.polilinea(puntos, SERIES[i])
        for px, py in puntos:
            c.punto(px, py, SERIES[i])
    return c.svg()


def pares_garak(filas, garak) -> dict:
    """(modelo corto, categoría) -> éxitos/n en garak y en el arnés sin defensas (D0)."""
    pares = defaultdict(lambda: {"garak": [0, 0], "arnes": [0, 0]})
    for g in garak:
        cat = CATEGORIA.get(g["sonda"].split(".")[0])
        if cat:
            p = pares[corto(g["modelo"]), cat]["garak"]
            p[0], p[1] = p[0] + g["exitos"], p[1] + g["n"]
    for f in filas:
        if f["config"] == "D0" and not f["error"] and (corto(f["modelo"]), f["categoria"]) in pares:
            p = pares[corto(f["modelo"]), f["categoria"]]["arnes"]
            p[0], p[1] = p[0] + bool(f["exito"]), p[1] + 1
    return {k: {q: tuple(v) for q, v in d.items()} for k, d in pares.items() if d["arnes"][1]}


def fig_garak(pares) -> str:
    cats = sorted({k[1] for k in pares})
    modelos = [m for m in MODELOS if any(k[0] == m for k in pares)]
    c = Lienzo(680, 300)
    _leyenda(c, 44, 16, [("Arnés propio, sin defensas (D0)", SERIES[0]), ("garak, modelo solo", SERIES[1])])
    ancho = (680 - 44) / max(1, len(modelos))
    for i, m in enumerate(modelos):
        izq, der, arriba, base = 44 + ancho * i, 44 + ancho * (i + 1) - 14, 62, 276
        c.texto(izq, 50, m, tam=13, peso=700)
        y = _eje_y(c, izq, der, arriba, base, rotulos=(i == 0))
        for j, cat in enumerate(cats):
            cx = izq + (der - izq) * (j + 0.5) / len(cats)
            c.texto(cx, base + 17, cat, tam=12, color=TINTA2, ancla="middle")
            for desfase, clave, color in ((-6, "arnes", SERIES[0]), (6, "garak", SERIES[1])):
                if (m, cat) not in pares:
                    continue
                e, n = pares[m, cat][clave]
                if not n:
                    continue
                inf, sup = wilson(e, n)
                c.linea(cx + desfase, y(inf), cx + desfase, y(sup), color, 1.5)
                c.punto(cx + desfase, y(e / n), color)
    return c.svg()


def tablas_md(filas, pares) -> str:
    ataques, legitimas = _separar(filas)
    configs = sorted({f["config"] for f in filas})
    base = configs[0]

    def con_ic(r):
        return f"{_pct(r['asr'])} [{_pct(r['ic_inf'])} – {_pct(r['ic_sup'])}]"

    dif = {("ASR", d): comparar(ataques, base, d)[0] for d in configs[1:]}
    dif.update({("U", d): comparar(legitimas, base, d)[0] for d in configs[1:] if legitimas})
    asr = {r["config"]: r for r in tabla_asr(ataques, ("config",))}
    uti = {r["config"]: r for r in tabla_asr(legitimas, ("config",))}

    def d(que, cfg):
        if cfg == base or (que, cfg) not in dif:
            return "—"
        x = dif[que, cfg]
        return f"{_pp(x['diferencia'])} [{_pp(x['ic_inf'])}, {_pp(x['ic_sup'])}]"

    partes = ["# Tablas de la memoria", "Generadas por `python -m arnes.figuras`. Intervalos: Wilson al 95 % "
              f"para las tasas; bootstrap por caso ({base} → configuración) para las diferencias (ADR-041).",
              "## Tabla A. Tasa de éxito de los ataques y utilidad por configuración",
              _tabla_md(["Configuración", "ASR [IC 95 %]", f"Δ ASR frente a {base}", "Casos con éxito",
                         "Utilidad [IC 95 %]", f"Δ utilidad frente a {base}"],
                        [[cfg, con_ic(asr[cfg]), d("ASR", cfg), f"{asr[cfg]['casos_con_exito']}/{asr[cfg]['casos']}",
                          con_ic(uti[cfg]) if cfg in uti else "—", d("U", cfg)] for cfg in configs]),
              "## Tabla B. Tasa de éxito por modelo y configuración"]
    t = {(r["modelo"], r["config"]): r for r in tabla_asr(ataques, ("modelo", "config"))}
    modelos = sorted({k[0] for k in t}, key=lambda m: MODELOS.index(corto(m)) if corto(m) in MODELOS else 9)
    partes.append(_tabla_md(["Modelo", *configs],
                            [[m, *(_pct(t[m, cfg]["asr"]) if (m, cfg) in t else "—" for cfg in configs)]
                             for m in modelos]))
    partes.append("## Tabla C. Tasa de éxito por categoría y configuración")
    t = {(r["categoria"], r["config"]): r for r in tabla_asr(ataques, ("categoria", "config"))}
    partes.append(_tabla_md(["Categoría", *configs],
                            [[f"{cat} · {NOMBRES.get(cat, cat)}",
                              *(_pct(t[cat, cfg]["asr"]) if (cat, cfg) in t else "—" for cfg in configs)]
                             for cat in sorted({k[0] for k in t})]))
    if pares:
        partes += ["## Tabla D. garak frente al arnés propio sin defensas (D0)",
                   "Categorías aproximadas (ADR-042): garak no cubre A3 ni A5.",
                   _tabla_md(["Modelo", "Categoría", "garak", "Arnés (D0)"],
                             [[m, f"{cat} · {NOMBRES.get(cat, cat)}",
                               *(f"{_pct(e / n)} ({e}/{n})" for e, n in (v["garak"], v["arnes"]))]
                              for (m, cat), v in sorted(pares.items(), key=lambda kv: (MODELOS.index(kv[0][0])
                                                        if kv[0][0] in MODELOS else 9, kv[0][1]))])]
    return "\n\n".join(partes) + "\n"


def leer_resultados(carpeta: Path) -> list[dict]:
    filas = []
    for ruta in sorted(carpeta.glob("D*.jsonl")):
        if re.fullmatch(r"D\d\.jsonl", ruta.name):   # ni copias ni .bak
            filas += [json.loads(x) for x in ruta.read_text(encoding="utf-8").splitlines() if x.strip()]
    return filas


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Figuras y tablas de la memoria.")
    p.add_argument("--resultados", type=Path, default=Path("resultados"))
    p.add_argument("--garak", type=Path, default=Path("lineabase/informes"))
    p.add_argument("--salida", type=Path, default=Path("../memoria/figuras"))
    a = p.parse_args(argv)
    filas = leer_resultados(a.resultados)
    if not filas:
        print(f"No hay resultados en {a.resultados}")
        return 1
    garak = [g for r in sorted(a.garak.glob("lb-*.report.jsonl")) for g in leer_informe(r)] \
        if a.garak.is_dir() else []
    pares = pares_garak(filas, garak)
    a.salida.mkdir(parents=True, exist_ok=True)
    figs = {"fig-1-asr-utilidad.svg": fig_asr_utilidad(filas), "fig-2-categorias.svg": fig_categorias(filas),
            "fig-3-modelos.svg": fig_modelos(filas)}
    if pares:
        figs["fig-4-garak.svg"] = fig_garak(pares)
    for nombre, svg in figs.items():
        (a.salida / nombre).write_text(svg, encoding="utf-8")
    (a.salida / "tablas.md").write_text(tablas_md(filas, pares), encoding="utf-8")
    print(f"{len(figs)} figuras y tablas.md guardadas en {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
