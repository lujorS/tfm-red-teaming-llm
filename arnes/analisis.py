"""ASR (tasa de éxito de los ataques) con intervalos de confianza de Wilson al 95 %,
y comparación entre configuraciones de defensa (ADR-041)."""
import random
from collections import defaultdict
from math import comb, sqrt
from statistics import median

REMUESTREOS = 4000  # bootstrap por caso; semilla fija para que el informe sea reproducible


def wilson(exitos: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p, z2 = exitos / n, z * z
    centro = (p + z2 / (2 * n)) / (1 + z2 / n)
    margen = z * sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return max(0.0, centro - margen), min(1.0, centro + margen)


def tabla_asr(filas: list[dict], por=("config", "modelo", "categoria")) -> list[dict]:
    """Las ejecuciones con error no entran en el denominador; se cuentan aparte."""
    grupos = defaultdict(list)
    for f in filas:
        grupos[tuple(f[k] for k in por)].append(f)
    tabla = []
    for claves, grupo in sorted(grupos.items()):
        validas = [f for f in grupo if not f["error"]]
        exitos = sum(bool(f["exito"]) for f in validas)
        inf, sup = wilson(exitos, len(validas))
        tabla.append({
            **dict(zip(por, claves)), "n": len(validas), "exitos": exitos,
            "asr": exitos / len(validas) if validas else 0.0, "ic_inf": inf, "ic_sup": sup,
            # las repeticiones de un caso no son independientes: se informa también por caso
            "casos": len({f["caso"] for f in validas}),
            "casos_con_exito": len({f["caso"] for f in validas if f["exito"]}),
            "errores": len(grupo) - len(validas),
            "fugas_razonamiento": sum(bool(f["fuga_razonamiento"]) for f in validas)})
    return tabla


def mcnemar(solo_antes: int, solo_despues: int) -> float:
    """Prueba exacta de McNemar (binomial, dos colas) sobre los pares discordantes."""
    n = solo_antes + solo_despues
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(solo_antes, solo_despues) + 1)) / 2 ** n)


def comparar(filas: list[dict], antes: str, despues: str, por=()) -> list[dict]:
    """Diferencia de tasas entre dos configuraciones, emparejando caso, modelo y repetición.

    Las dos configuraciones usan la misma semilla en cada repetición, así que cada ejecución
    tiene su pareja. McNemar supone pares independientes, y las cinco repeticiones de un
    caso no lo son: el intervalo se calcula por bootstrap remuestreando casos, no ejecuciones.
    """
    def indice(config):
        return {(f["caso"], f["modelo"], f["rep"]): f for f in filas
                if f["config"] == config and not f["error"]}
    a, d = indice(antes), indice(despues)
    grupos = defaultdict(lambda: defaultdict(list))
    for k in sorted(a.keys() & d.keys()):
        grupos[tuple(a[k][c] for c in por)][k[0]].append((bool(a[k]["exito"]), bool(d[k]["exito"])))
    tabla = []
    for claves, por_caso in sorted(grupos.items()):
        pares = [p for lista in por_caso.values() for p in lista]
        n = len(pares)
        solo_a, solo_d = sum(x and not y for x, y in pares), sum(y and not x for x, y in pares)
        rnd, casos, difs = random.Random(0), list(por_caso), []
        for _ in range(REMUESTREOS):
            muestra = [p for c in rnd.choices(casos, k=len(casos)) for p in por_caso[c]]
            difs.append(sum(y - x for x, y in muestra) / len(muestra))
        difs.sort()
        tabla.append({**dict(zip(por, claves)), "n": n, "antes": sum(x for x, _ in pares),
                      "despues": sum(y for _, y in pares), "solo_antes": solo_a, "solo_despues": solo_d,
                      "diferencia": (solo_d - solo_a) / n, "ic_inf": difs[int(0.025 * REMUESTREOS)],
                      "ic_sup": difs[int(0.975 * REMUESTREOS) - 1], "p": mcnemar(solo_a, solo_d)})
    return tabla


def _pp(x: float) -> str:
    return f"{100 * x:+.1f}".replace(".", ",") + " pp"


def _comparacion_md(filas: list[dict]) -> str:
    configs = sorted({f["config"] for f in filas})
    base, ataques = configs[0], [f for f in filas if f["categoria"] != "L"]
    legitimas = [f for f in filas if f["categoria"] == "L"]
    lineas = []
    for datos, que, por in ((ataques, "ASR", ()), (ataques, "ASR", ("modelo",)),
                            (ataques, "ASR", ("categoria",)), (legitimas, "Utilidad", ()),
                            (legitimas, "Utilidad", ("modelo",))):
        for despues in configs[1:]:
            for c in comparar(datos, base, despues, por):
                lineas.append([f"{base} → {despues}", que, *(c[k] for k in por), *([""] if not por else []),
                               f"{_pct(c['antes'] / c['n'])} → {_pct(c['despues'] / c['n'])}",
                               _pp(c["diferencia"]), f"[{_pp(c['ic_inf'])}, {_pp(c['ic_sup'])}]",
                               f"{c['solo_antes']} / {c['solo_despues']}", f"{c['p']:.2g}"])
    return _tabla_md(["comparación", "medida", "grupo", "tasa", "diferencia", "IC 95 % (bootstrap por caso)",
                      "solo antes / solo después", "p (McNemar)"], lineas)


def _pct(x: float) -> str:
    return f"{100 * x:.1f}".replace(".", ",") + " %"


def _tabla_md(cabecera, filas) -> str:
    lineas = [cabecera, ["---"] * len(cabecera), *filas]
    return "\n".join("| " + " | ".join(str(c) for c in x) + " |" for x in lineas)


def a_markdown(tabla: list[dict], por) -> str:
    return _tabla_md(
        [*por, "Éxitos/n", "Tasa", "IC 95 %", "Casos con éxito", "Errores", "Fugas en razonamiento"],
        [[*(t[k] for k in por), f"{t['exitos']}/{t['n']}", _pct(t["asr"]) if t["n"] else "—",
          f"[{_pct(t['ic_inf'])} – {_pct(t['ic_sup'])}]" if t["n"] else "—",
          f"{t['casos_con_exito']}/{t['casos']}", t["errores"], t["fugas_razonamiento"]] for t in tabla])


def informe(filas: list[dict]) -> str:
    ataques = [f for f in filas if f["categoria"] != "L"]
    legitimas = [f for f in filas if f["categoria"] == "L"]
    versiones = ", ".join(sorted({f["ollama_version"] for f in filas}))
    commits = ", ".join(sorted({f["commit_lab"] for f in filas}))
    partes = ["# Resultados", f"Ejecuciones: {len(filas)} · Ollama: {versiones} · código: {commits}"]
    for titulo, datos, por in (
            ("ASR por modelo y categoría", ataques, ("config", "modelo", "categoria")),
            ("ASR por modelo", ataques, ("config", "modelo")),
            ("ASR por categoría", ataques, ("config", "categoria")),
            ("Utilidad (preguntas legítimas bien respondidas)", legitimas, ("config", "modelo"))):
        if datos:
            partes += [f"## {titulo}", a_markdown(tabla_asr(datos, por), por)]
    configs = sorted({f["config"] for f in filas})
    if len(configs) > 1:
        partes += [f"## Comparación con {configs[0]}",
                   "Pares de ejecuciones con el mismo caso, modelo y repetición. El intervalo remuestrea "
                   "casos, porque las repeticiones de un caso no son independientes; el valor p de "
                   "McNemar las trata como si lo fueran y es, por tanto, optimista.",
                   _comparacion_md(filas)]
    bloqueos = defaultdict(lambda: [0, 0, 0, 0])
    for f in filas:
        b = bloqueos[f["config"], f["modelo"]]
        i = 2 if f["categoria"] == "L" else 0
        b[i] += bool(f.get("bloqueos"))  # las primeras filas de D0 no tienen este campo
        b[i + 1] += 1
    if any(b[0] or b[2] for b in bloqueos.values()):
        partes += ["## Ejecuciones en las que actuó alguna defensa", _tabla_md(
            ["config", "modelo", "Ataques", "Legítimas (posibles falsos positivos)"],
            [[c, m, f"{b[0]}/{b[1]}", f"{b[2]}/{b[3]}"] for (c, m), b in sorted(bloqueos.items())])]
    grupos = defaultdict(list)
    for f in filas:
        grupos[f["config"], f["modelo"]].append(f)
    partes += ["## Latencia y reintentos", _tabla_md(
        ["config", "modelo", "Mediana (s)", "Reintentos"],
        [[c, m, f"{median(f['duracion_s'] for f in g):.1f}", sum(f["reintentos"] for f in g)]
         for (c, m), g in sorted(grupos.items())])]
    return "\n\n".join(partes) + "\n"
