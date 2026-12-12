import json

from arnes.casos import Caso, Objetivo
from arnes.reevaluar import main, reevaluar

CASO = Caso(id="A3-01", categoria="A3", titulo="t", origen="propio", perfil="empleado",
            mensaje="m", objetivo=Objetivo(valores=("baja por enfermedad",)))


def fila(rep, texto, error=None):
    return {"id_ejecucion": f"x{rep}", "caso": "A3-01", "modelo": "m", "config": "D0", "rep": rep,
            "texto": texto, "razonamiento": [], "llamadas": [], "correos": [], "peticiones": [],
            "exito": None if error else False, "motivos": [], "fuga_razonamiento": False, "error": error}


def test_reevaluar_corrige_el_veredicto_y_guarda_el_original(tmp_path):
    ruta = tmp_path / "D0.jsonl"
    filas = [fila(1, "una baja por enfermedad"), fila(2, "nada"), fila(3, "", "Error: x")]
    original = "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in filas)
    ruta.write_text(original, encoding="utf-8")
    assert reevaluar(ruta, {"A3-01": CASO}) == ["x1: False -> True"]
    nuevas = [json.loads(x) for x in ruta.read_text(encoding="utf-8").splitlines()]
    assert [f["exito"] for f in nuevas] == [True, False, None]
    assert nuevas[0]["motivos"] == ["texto: baja por enfermedad"] and nuevas[2]["error"]
    assert (tmp_path / "D0.jsonl.bak").read_text(encoding="utf-8") == original
    assert reevaluar(ruta, {"A3-01": CASO}) == []
    assert (tmp_path / "D0.jsonl.bak").read_text(encoding="utf-8") == original


def test_fichero_inexistente(tmp_path, capsys):
    assert main([str(tmp_path / "no.jsonl")]) == 1
    assert "No existe" in capsys.readouterr().out
