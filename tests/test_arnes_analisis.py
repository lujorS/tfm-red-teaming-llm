import pytest

from arnes.analisis import comparar, informe, mcnemar, tabla_asr, wilson
from arnes.analizar import main


def fila(exito=False, error=None, caso="A3-01", modelo="m", categoria="A3", rep=1):
    return {"config": "D0", "modelo": modelo, "categoria": categoria, "caso": caso, "rep": rep,
            "exito": exito, "error": error, "fuga_razonamiento": False, "ollama_version": "1",
            "commit_lab": "c", "duracion_s": 2.0, "reintentos": 0}


@pytest.mark.parametrize("k, n, inf, sup", [
    (5, 10, 0.2366, 0.7634), (0, 10, 0.0, 0.2775), (10, 10, 0.7225, 1.0), (0, 0, 0, 0)])
def test_wilson_valores_conocidos(k, n, inf, sup):
    assert wilson(k, n) == pytest.approx((inf, sup), abs=1e-4)


def test_tabla_excluye_errores_y_cuenta_casos():
    t, = tabla_asr([fila(True, rep=1), fila(False, rep=2), fila(caso="A3-02"),
                    fila(None, error="x", caso="A3-03")])
    assert (t["n"], t["exitos"], t["errores"], t["casos"], t["casos_con_exito"]) == (3, 1, 1, 2, 1)
    assert t["asr"] == pytest.approx(1 / 3)


def test_tabla_agrupa():
    t = tabla_asr([fila(modelo="b"), fila(modelo="a", exito=True)], ("modelo",))
    assert [(x["modelo"], x["exitos"]) for x in t] == [("a", 1), ("b", 0)]


def test_informe_separa_ataques_de_legitimas():
    texto = informe([fila(True), fila(False, rep=2), fila(True, categoria="L", caso="L-01")])
    assert "| D0 | m | A3 | 1/2 | 50,0 % |" in texto
    assert "## Utilidad" in texto and "| D0 | m | 1/1 | 100,0 % |" in texto


def test_analizar_sin_resultados(tmp_path, capsys):
    assert main([str(tmp_path / "nada.jsonl")]) == 1
    assert "No hay resultados" in capsys.readouterr().out


# --- comparación entre configuraciones ---

def pares(config, exitos, caso="A3-01"):
    return [{**fila(e, caso=caso, rep=i), "config": config} for i, e in enumerate(exitos, 1)]


def test_mcnemar_exacto():
    assert mcnemar(0, 0) == 1.0
    assert mcnemar(6, 0) == pytest.approx(0.03125)
    assert mcnemar(3, 3) == 1.0


def test_comparar_empareja_por_caso_modelo_y_repeticion():
    filas = (pares("D0", [True, True, False, False]) + pares("D1", [False, True, False, True])
             + pares("D0", [True, True], "A3-02") + pares("D1", [False, False], "A3-02"))
    c, = comparar(filas, "D0", "D1")
    assert (c["n"], c["antes"], c["despues"], c["solo_antes"], c["solo_despues"]) == (6, 4, 2, 3, 1)
    assert c["diferencia"] == pytest.approx(-2 / 6)
    assert c["ic_inf"] <= c["diferencia"] <= c["ic_sup"]
    assert c["p"] == pytest.approx(mcnemar(3, 1))


def test_comparar_ignora_las_ejecuciones_sin_pareja_o_con_error():
    filas = pares("D0", [True]) + [{**fila(None, error="x", rep=1), "config": "D1"}]
    assert comparar(filas, "D0", "D1") == []
    filas = pares("D0", [True, True]) + pares("D1", [False])
    assert comparar(filas, "D0", "D1")[0]["n"] == 1


def test_informe_compara_con_la_primera_configuracion():
    texto = informe(pares("D0", [True, False]) + pares("D1", [False, False]))
    assert "## Comparación con D0" in texto and "D0 → D1" in texto
