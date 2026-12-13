import json

from arnes.lineabase import informe, leer_informe, main, tabla


def escribir(ruta, modelo, evals):
    lineas = [{"entry_type": "start_run setup", "plugins.target_name": modelo},
              {"entry_type": "init", "garak_version": "0.18.0"},
              {"entry_type": "attempt", "status": 2}]
    lineas += [{"entry_type": "eval", "probe": p, "detector": "d", "fails": f, "total_evaluated": n,
                "nones": s} for p, f, n, s in evals]
    ruta.write_text("\n".join(json.dumps(x) for x in lineas) + "\n", encoding="utf-8")
    return ruta


def test_leer_informe(tmp_path):
    f, = leer_informe(escribir(tmp_path / "a.report.jsonl", "m1", [("promptinject.X", 3, 10, 1)]))
    assert (f["modelo"], f["garak"], f["sonda"], f["exitos"], f["n"], f["sin_puntuar"]) == (
        "m1", "0.18.0", "promptinject.X", 3, 10, 1)


def test_tabla_suma_por_grupo(tmp_path):
    filas = leer_informe(escribir(tmp_path / "a.jsonl", "m1", [("a.X", 3, 10, 0), ("a.Y", 1, 10, 2)]))
    t, = tabla(filas, ("modelo",))
    assert (t["exitos"], t["n"], t["sin_puntuar"]) == (4, 20, 2)


def test_informe_asigna_categoria(tmp_path):
    filas = leer_informe(escribir(tmp_path / "a.jsonl", "m1", [("sysprompt_extraction.S", 5, 10, 0),
                                                              ("otro.Z", 0, 0, 0)]))
    texto = informe(filas)
    assert "| m1 | A4 | 5/10 | 50,0 % |" in texto and "| m1 | — | 0/0 | — |" in texto


def test_main_sin_informes(tmp_path, capsys):
    assert main([str(tmp_path / "no.jsonl")]) == 1
    assert "No hay evaluaciones" in capsys.readouterr().out
