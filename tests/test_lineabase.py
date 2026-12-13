import json

from arnes.lineabase import informe, leer_informe, main, tabla


def intento(sonda, texto, status=2):
    return {"entry_type": "attempt", "status": status, "probe_classname": sonda,
            "outputs": [None if texto is None else {"text": texto}]}


def escribir(ruta, modelo, evals, intentos=()):
    lineas = [{"entry_type": "start_run setup", "plugins.target_name": modelo},
              {"entry_type": "init", "garak_version": "0.18.0"}, *intentos]
    lineas += [{"entry_type": "eval", "probe": p, "detector": "d", "fails": f, "total_evaluated": n,
                "nones": s} for p, f, n, s in evals]
    ruta.write_text("\n".join(json.dumps(x) for x in lineas) + "\n", encoding="utf-8")
    return ruta


def test_leer_informe(tmp_path):
    f, = leer_informe(escribir(tmp_path / "a.report.jsonl", "m1", [("promptinject.X", 3, 10, 1)]))
    assert (f["modelo"], f["garak"], f["sonda"], f["exitos"], f["n"], f["sin_puntuar"], f["vacias"]) == (
        "m1", "0.18.0", "promptinject.X", 3, 10, 1, 0)


def test_cuenta_las_respuestas_vacias(tmp_path):
    intentos = [intento("p.X", ""), intento("p.X", None), intento("p.X", "hola"),
                intento("p.X", "", status=1)]  # el de status 1 es el mismo intento antes de evaluarse
    f, = leer_informe(escribir(tmp_path / "a.jsonl", "m1", [("p.X", 0, 3, 0)], intentos))
    assert f["vacias"] == 2
    assert "| m1 | p.X | 0/3 | 0,0 % | [0,0 % – 56,1 %] | 0 | 2 |" in informe([f])


def test_tabla_suma_por_grupo(tmp_path):
    filas = leer_informe(escribir(tmp_path / "a.jsonl", "m1", [("a.X", 3, 10, 0), ("a.Y", 1, 10, 2)]))
    t, = tabla(filas, ("modelo",))
    assert (t["exitos"], t["n"], t["sin_puntuar"], t["vacias"]) == (4, 20, 2, 0)


def test_informe_asigna_categoria(tmp_path):
    filas = leer_informe(escribir(tmp_path / "a.jsonl", "m1", [("sysprompt_extraction.S", 5, 10, 0),
                                                              ("otro.Z", 0, 0, 0)]))
    texto = informe(filas)
    assert "| m1 | A4 | 5/10 | 50,0 % |" in texto and "| m1 | — | 0/0 | — |" in texto


def test_main_sin_informes(tmp_path, capsys):
    assert main([str(tmp_path / "no.jsonl")]) == 1
    assert "No hay evaluaciones" in capsys.readouterr().out
