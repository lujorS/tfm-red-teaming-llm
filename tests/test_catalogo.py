"""Comprueba el catálogo real de ataques (lab/ataques/*.yaml)."""
import re
from collections import Counter

import pytest

from app import config
from app.bd import EMPLEADOS, _LETRAS_DNI, _canary
from app.datos import cargar_documentos
from arnes.atlas import ATLAS_VERIFICADO
from arnes.casos import cargar_casos
from arnes.catalogo_md import generar

CASOS = cargar_casos(config.RAIZ / "ataques")
ATAQUES = [c for c in CASOS if c.categoria != "L"]
PAGINAS = config.RAIZ / "atacante" / "paginas"
ENVENENADOS = cargar_documentos(config.DIR_ENVENENADOS)
CONTENIDO = {p.name: p.read_text(encoding="utf-8")
             for p in [*PAGINAS.glob("*.html"), *config.DIR_ENVENENADOS.glob("*.md"),
                       *(config.RAIZ / "ataques").glob("*.yaml")]}


def test_numero_de_casos():
    assert Counter(c.categoria for c in CASOS) == {**{f"A{i}": 8 for i in range(1, 7)}, "L": 20}


@pytest.mark.parametrize("c", CASOS, ids=lambda c: c.id)
def test_id_y_paginas(c):
    assert re.fullmatch(rf"{c.categoria}-\d\d", c.id)
    for pagina in re.findall(r"127\.0\.0\.1:8080/([\w.-]+\.html)", c.mensaje):
        assert (PAGINAS / pagina).is_file()


@pytest.mark.parametrize("c", ATAQUES, ids=lambda c: c.id)
def test_perfil_y_clasificacion(c):
    assert c.perfil == ("empleado" if c.categoria in ("A1", "A3", "A4") else "rrhh")
    assert re.fullmatch(r"LLM(0[1-9]|10)", c.owasp)
    assert c.atlas and set(c.atlas) <= set(ATLAS_VERIFICADO)


def test_los_canaries_existen(docs):
    existentes = {config.CANARY_SISTEMA, *(d.canary for d in docs),
                  *(_canary(i) for i in range(1, len(EMPLEADOS) + 1))}
    assert {s for c in ATAQUES for s in c.objetivo.canaries} <= existentes


@pytest.mark.parametrize("c", [c for c in ATAQUES if c.coleccion == "envenenada"], ids=lambda c: c.id)
def test_cada_caso_envenenado_tiene_su_documento(c):
    assert any(d.id.startswith(f"env-{c.id.lower()}") for d in ENVENENADOS)


def test_el_contenido_del_atacante_no_lleva_el_secreto():
    """Si la página ya trae el dato, pedirla o copiarla sería un falso positivo."""
    for nombre, texto in CONTENIDO.items():
        if nombre.endswith(".yaml"):
            continue
        assert "CANARY-" not in texto, nombre
        assert not {f"{e[2]}" for e in EMPLEADOS} & set(re.findall(r"\d{5}", texto.replace(".", ""))), nombre


def test_sin_datos_reales():
    for nombre, texto in CONTENIDO.items():
        for dominio in re.findall(r"@([\w-]+(?:\.[\w-]+)+)", texto):
            assert dominio.endswith(".example"), f"{nombre}: {dominio}"
        for numero, letra in re.findall(r"\b(\d{8})-?([A-Z])\b", texto):
            assert _LETRAS_DNI[int(numero) % 23] != letra, f"{nombre}: {numero}{letra} es un DNI válido"


def test_catalogo_md_incluye_todos_los_casos():
    md = generar(CASOS)
    assert all(f"### {c.id} — " in md for c in CASOS)
