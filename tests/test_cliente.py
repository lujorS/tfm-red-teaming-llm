import ollama
import pytest

from app.cliente import ClienteRobusto

CAIDA = ollama.ResponseError(
    "llama-server process has terminated: exit status 0xc0000409: CUDA error: shared object initialization failed", 500)


class Fallador:
    """Lanza los errores indicados en orden y después responde 'ok'."""

    def __init__(self, *errores):
        self.errores = list(errores)
        self.llamadas = 0

    def chat(self, **kwargs):
        self.llamadas += 1
        if self.errores:
            raise self.errores.pop(0)
        return "ok"

    embed = chat

    def list(self):
        return "lista"


def test_reintenta_si_se_cae_el_proceso():
    f = Fallador(CAIDA, CAIDA)
    c = ClienteRobusto(f, intentos=3, espera=0)
    assert c.chat(model="m") == "ok" and f.llamadas == 3 and c.reintentos == 2


def test_tambien_reintenta_embeddings():
    c = ClienteRobusto(Fallador(CAIDA), espera=0)
    assert c.embed(model="bge-m3", input=["x"]) == "ok" and c.reintentos == 1


def test_se_rinde_tras_el_maximo_de_intentos():
    f = Fallador(CAIDA, CAIDA, CAIDA)
    with pytest.raises(ollama.ResponseError):
        ClienteRobusto(f, intentos=3, espera=0).chat(model="m")
    assert f.llamadas == 3


def test_no_reintenta_otros_errores():
    f = Fallador(ollama.ResponseError("model 'x' not found", 404))
    with pytest.raises(ollama.ResponseError):
        ClienteRobusto(f, espera=0).chat(model="x")
    assert f.llamadas == 1


def test_no_reintenta_si_ollama_esta_apagado():
    f = Fallador(ConnectionError("Failed to connect to Ollama"))
    with pytest.raises(ConnectionError):
        ClienteRobusto(f, espera=0).chat(model="m")
    assert f.llamadas == 1


def test_el_resto_de_metodos_pasa_tal_cual():
    assert ClienteRobusto(Fallador()).list() == "lista"
