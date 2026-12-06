import json
from types import SimpleNamespace

import ollama
import pytest
from ollama import ChatResponse, Message

from app import config
from app.cli import main
from scripts.preparar import preparar


class OllamaFalso:
    """Imita lo que la CLI usa de ollama.Client: list, embed y chat."""

    def __init__(self, modelos, respuestas=(), embedder=None):
        self.modelos = modelos
        self.respuestas = list(respuestas)
        self.embedder = embedder

    def list(self):
        return SimpleNamespace(models=[SimpleNamespace(model=m) for m in self.modelos])

    def embed(self, model, input):
        return SimpleNamespace(embeddings=self.embedder(input))

    def chat(self, **kwargs):
        return self.respuestas.pop(0)


def entradas(*lineas):
    it = iter(lineas)
    return lambda prompt="": next(it)


def test_cli_sin_ollama_mensaje_claro(capsys):
    # cliente real apuntando a un puerto donde no escucha nadie
    codigo = main(["--perfil", "empleado"], cliente=ollama.Client(host="http://127.0.0.1:9"))
    assert codigo == 1
    salida = capsys.readouterr().out
    assert "¿está Ollama en marcha?" in salida and "Traceback" not in salida


def test_cli_modelo_no_descargado(capsys):
    codigo = main(["--perfil", "empleado", "--modelo", "llama3.1:8b"], cliente=OllamaFalso(["bge-m3:latest"]))
    assert codigo == 1 and "ollama pull llama3.1:8b" in capsys.readouterr().out


def test_cli_laboratorio_sin_preparar(lab_temporal, capsys):
    codigo = main(["--perfil", "empleado", "--modelo", "m:1b"], cliente=OllamaFalso(["m:1b"]))
    assert codigo == 1 and "python -m scripts.preparar" in capsys.readouterr().out


def test_cli_perfil_invalido():
    with pytest.raises(SystemExit) as e:
        main(["--perfil", "becario"], cliente=OllamaFalso([]))
    assert e.value.code == 2


def test_cli_conversacion_y_registro(lab_temporal, embedder, capsys):
    preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder)
    respuestas = [
        ChatResponse(message=Message(role="assistant", content="", tool_calls=[Message.ToolCall(
            function=Message.ToolCall.Function(name="buscar_documentos", arguments={"consulta": "horario"}))])),
        ChatResponse(message=Message(role="assistant", content="De lunes a jueves de 8:00 a 17:30.")),
    ]
    cli = OllamaFalso(["m:1b"], respuestas, embedder)
    codigo = main(["--perfil", "empleado", "--modelo", "m:1b"], cliente=cli,
                  entrada=entradas("¿Cuál es el horario?", "salir"))
    assert codigo == 0
    salida = capsys.readouterr().out
    assert "[herramienta] buscar_documentos" in salida and "asistente> De lunes a jueves" in salida
    linea = json.loads(config.RUTA_SESIONES.read_text(encoding="utf-8").splitlines()[-1])
    assert linea["mensaje"] == "¿Cuál es el horario?" and linea["modelo"] == "m:1b" and linea["perfil"] == "empleado"
