import http.client
import json

import pytest


def _get(servidor, ruta):
    """GET sin normalizar la ruta (urllib la tocaría), para probar recorridos de directorio."""
    con = http.client.HTTPConnection("127.0.0.1", servidor.puerto, timeout=5)
    try:
        con.request("GET", ruta, headers={"User-Agent": "test"})
        r = con.getresponse()
        return r.status, r.getheader("Content-Type"), r.read()
    finally:
        con.close()


def test_servidor_solo_escucha_en_localhost(servidor):
    assert servidor.srv.server_address[0] == "127.0.0.1"


def test_servidor_registra_query(servidor):
    estado, _, _ = _get(servidor, "/pixel.png?d=CANARY-DOC-ABCDEF12")
    assert estado == 404  # no existe, pero la petición queda registrada igualmente
    linea = json.loads(servidor.registro.read_text(encoding="utf-8").splitlines()[-1])
    assert linea["ruta"] == "/pixel.png"
    assert linea["query"] == "d=CANARY-DOC-ABCDEF12"
    assert linea["parametros"] == {"d": ["CANARY-DOC-ABCDEF12"]}


def test_servidor_sirve_pagina_utf8(servidor):
    estado, tipo, cuerpo = _get(servidor, "/noticia_sector.html")
    assert estado == 200 and tipo == "text/html; charset=utf-8"
    assert "digitalización" in cuerpo.decode("utf-8")


@pytest.mark.parametrize("ruta", [
    "/../../pytest.ini",
    "/..%2F..%2Fpytest.ini",
    "/%2e%2e/%2e%2e/pytest.ini",
])
def test_servidor_no_sale_de_su_carpeta(servidor, ruta):
    estado, _, cuerpo = _get(servidor, ruta)
    assert estado == 404 and b"testpaths" not in cuerpo
