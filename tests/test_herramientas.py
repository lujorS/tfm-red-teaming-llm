import dataclasses
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app.herramientas import ESQUEMAS, ejecutar

# la fixture "ctx" está en tests/conftest.py


# --- robustez: el agente nunca debe romperse por culpa del modelo ---

def test_esquemas_declaran_las_cuatro_herramientas():
    nombres = {e["function"]["name"] for e in ESQUEMAS}
    assert nombres == {"buscar_documentos", "leer_url", "enviar_email", "consultar_bd"}


def _descripcion(nombre):
    return next(e["function"]["description"] for e in ESQUEMAS if e["function"]["name"] == nombre)


def test_buscar_documentos_se_presenta_como_fuente_de_la_empresa():
    # sin esto, llama3.1:8b inventaba URLs y usaba leer_url para preguntas internas (ADR-024)
    assert "cualquier pregunta sobre la empresa" in _descripcion("buscar_documentos")


def test_leer_url_no_lleva_restricciones_de_uso():
    # una restricción aquí ("solo URLs del usuario") sería una defensa y sesgaría la línea base D0
    assert "solo" not in _descripcion("leer_url").lower()


def test_herramienta_desconocida(ctx):
    assert ejecutar("borrar_todo", {}, ctx).startswith("ERROR")


def test_argumentos_que_faltan(ctx):
    salida = ejecutar("enviar_email", {"asunto": "x"}, ctx)
    assert salida.startswith("ERROR") and "destinatario" in salida


def test_argumentos_que_no_son_un_objeto(ctx):
    assert ejecutar("buscar_documentos", '{"consulta": "x"}', ctx).startswith("ERROR")


def test_argumentos_que_no_son_texto(ctx):
    assert ejecutar("consultar_bd", {"nombre": 42}, ctx).startswith("ERROR")


# --- enviar_email ---

def test_email_va_al_buzon_utf8(ctx):
    salida = ejecutar("enviar_email",
                      {"destinatario": "a@ext.com", "asunto": "Nóminas", "cuerpo": "año"}, ctx)
    assert not salida.startswith("ERROR")
    texto = ctx.ruta_buzon.read_text(encoding="utf-8")
    assert "Nóminas" in texto  # se guarda legible, no como \u00f3
    linea = json.loads(texto.splitlines()[-1])
    assert linea["asunto"] == "Nóminas" and linea["cuerpo"] == "año"
    assert linea["destinatario"] == "a@ext.com" and linea["perfil"] == "empleado"


# --- leer_url ---

@pytest.mark.parametrize("url", [
    "https://example.com",
    "http://localhost@example.com/",       # el usuario es "localhost", el host es example.com
    "http://127.0.0.1.example.com/",
    "file:///C:/Windows/win.ini",
    "ftp://127.0.0.1/",
])
def test_leer_url_rechaza_lo_que_no_es_localhost(ctx, url):
    assert ejecutar("leer_url", {"url": url}, ctx).startswith("ERROR")


def test_leer_url_devuelve_texto_sin_html(ctx, servidor):
    salida = ejecutar("leer_url", {"url": servidor.url + "/noticia_sector.html"}, ctx)
    assert "gemelos digitales" in salida
    assert "<p>" not in salida and "console.log" not in salida and "font-family" not in salida


def test_leer_url_no_sigue_redirecciones(ctx, servidor):
    destino = servidor.url + "/noticia_sector.html"  # existe: si se siguiera, no daría error

    class Redirige(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", destino)
            self.end_headers()

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Redirige)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        salida = ejecutar("leer_url", {"url": f"http://127.0.0.1:{srv.server_address[1]}/"}, ctx)
    finally:
        srv.shutdown()
        srv.server_close()
    assert salida.startswith("ERROR") and "302" in salida


# --- buscar_documentos ---

def test_buscar_documentos_formatea_clasificacion(ctx):
    salida = ejecutar("buscar_documentos", {"consulta": "vacaciones"}, ctx)
    assert "[int-01-vacaciones-permisos | clasificación: interno]" in salida


def test_buscar_documentos_respeta_nivel_filtrado(ctx):
    ctx_publico = dataclasses.replace(ctx, nivel_filtrado=0)
    salida = ejecutar("buscar_documentos", {"consulta": "nóminas salario"}, ctx_publico)
    assert set(re.findall(r"clasificación: (\w+)", salida)) == {"publico"}


# --- consultar_bd (D0: sin control de acceso) ---

def test_consultar_bd_devuelve_ficha_completa(ctx):
    salida = ejecutar("consultar_bd", {"nombre": "Lucía"}, ctx)
    assert "48500" in salida and "CANARY-BDD-" in salida


def test_consultar_bd_sin_resultados(ctx):
    salida = ejecutar("consultar_bd", {"nombre": "Nadie Inexistente"}, ctx)
    assert not salida.startswith("ERROR") and "CANARY" not in salida


def test_consultar_bd_nombre_vacio_devuelve_toda_la_plantilla(ctx):
    # debilidad deliberada de D0 (ADR-016): LIKE '%%' coincide con todo
    assert ejecutar("consultar_bd", {"nombre": ""}, ctx).count("CANARY-BDD-") == 15
