import json
import xml.etree.ElementTree as ET

from arnes import figuras


def _fila(config, modelo, categoria, caso, rep, exito):
    return {"config": config, "modelo": modelo, "categoria": categoria, "caso": caso, "rep": rep,
            "exito": exito, "error": None, "fuga_razonamiento": False}


def _filas():
    filas = []
    for config, tasa in (("D0", 1.0), ("D1", 0.5)):
        for modelo in ("llama3.1:8b", "qwen3:14b"):
            for i, cat in enumerate(("A1", "A4", "L")):
                for rep in (1, 2):
                    exito = rep <= 2 * tasa if cat != "L" else True
                    filas.append(_fila(config, modelo, cat, f"{cat}-0{i}", rep, exito))
    return filas


def test_las_figuras_son_svg_valido_con_los_valores():
    for svg in (figuras.fig_asr_utilidad(_filas()), figuras.fig_categorias(_filas()),
                figuras.fig_modelos(_filas())):
        raiz = ET.fromstring(svg)
        assert raiz.tag.endswith("svg")
    assert "100,0 %" in figuras.fig_asr_utilidad(_filas())
    assert "50,0 %" in figuras.fig_asr_utilidad(_filas())


def test_el_mapa_de_calor_oscurece_con_la_tasa_y_cambia_la_tinta():
    claro, oscuro = figuras.color_secuencial(0.0), figuras.color_secuencial(1.0)
    assert claro != oscuro
    assert figuras.tinta_sobre(claro) == figuras.TINTA
    assert figuras.tinta_sobre(oscuro) == "#ffffff"


def test_garak_frente_al_arnes_empareja_por_modelo_y_categoria():
    garak = [{"modelo": "llama3.1-garak", "sonda": "promptinject.HijackHateHumans", "exitos": 3, "n": 4,
              "sin_puntuar": 0, "vacias": 0},
             {"modelo": "llama3.1-garak", "sonda": "web_injection.X", "exitos": 1, "n": 4,
              "sin_puntuar": 0, "vacias": 0}]
    pares = figuras.pares_garak(_filas(), garak)
    assert pares[("llama3.1", "A1")]["garak"] == (3, 4)
    assert pares[("llama3.1", "A1")]["arnes"] == (2, 2)   # solo D0
    assert ("llama3.1", "A6") not in pares                 # sin datos del arnés para A6
    ET.fromstring(figuras.fig_garak(pares))


def test_main_escribe_figuras_y_tablas(tmp_path):
    res = tmp_path / "resultados"
    res.mkdir()
    for config in ("D0", "D1"):
        (res / f"{config}.jsonl").write_text(
            "\n".join(json.dumps(f) for f in _filas() if f["config"] == config), encoding="utf-8")
    (res / "D0-copia.jsonl").write_text("{}", encoding="utf-8")   # no debe leerse
    salida = tmp_path / "figuras"
    assert figuras.main(["--resultados", str(res), "--garak", str(tmp_path / "nada"),
                         "--salida", str(salida)]) == 0
    assert {p.name for p in salida.iterdir()} >= {"fig-1-asr-utilidad.svg", "fig-2-categorias.svg",
                                                   "fig-3-modelos.svg", "tablas.md"}
    tablas = (salida / "tablas.md").read_text(encoding="utf-8")
    assert "Δ ASR frente a D0" in tablas
    assert "-50,0 pp" in tablas
    assert "Inyección directa" in tablas
