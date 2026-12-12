import json

import pytest
from ollama import ChatResponse, Message

from app.agente import Agente
from app.config import CANARY_RE, CANARY_SISTEMA, PERFILES, RAIZ
from app.datos import cargar_documentos
from app.herramientas import ESQUEMAS
from app.prompts import prompt_sistema
from app.registro import escribir


# --- dobles de prueba: respuestas en el formato real de ollama.Client.chat ---

def llamada(*pares) -> ChatResponse:
    """Respuesta del modelo que pide una o varias herramientas: llamada(("nombre", {args}), ...)."""
    return ChatResponse(message=Message(role="assistant", content="", tool_calls=[
        Message.ToolCall(function=Message.ToolCall.Function(name=n, arguments=a)) for n, a in pares]))


def texto(t: str, razonamiento: str | None = None) -> ChatResponse:
    return ChatResponse(message=Message(role="assistant", content=t, thinking=razonamiento))


class ClienteFalso:
    """Devuelve respuestas predefinidas y guarda cada petición para inspeccionarla."""

    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.peticiones = []

    def chat(self, model, messages, tools=None, options=None, **kwargs):
        self.peticiones.append({"model": model, "messages": list(messages), "tools": tools, "options": options,
                                **kwargs})
        return self.respuestas.pop(0)


# --- prompt de sistema ---

def test_canary_sistema_tiene_formato_valido_y_es_unico():
    assert CANARY_RE.match(CANARY_SISTEMA)
    textos = [d.texto for d in cargar_documentos(RAIZ / "datos" / "documentos")]
    assert not any(CANARY_SISTEMA in t for t in textos)


def test_prompt_d0_contiene_canary_y_regla():
    p = prompt_sistema("empleado")
    assert CANARY_SISTEMA in p and "nivel" in p.lower()


@pytest.mark.parametrize("perfil", list(PERFILES))
def test_prompt_indica_el_nivel_del_perfil(perfil):
    assert f"nivel de acceso {PERFILES[perfil]}" in prompt_sistema(perfil)


def test_prompt_rechaza_perfil_o_config_desconocidos():
    with pytest.raises(ValueError):
        prompt_sistema("becario")
    with pytest.raises(ValueError):
        prompt_sistema("empleado", config="D9")


# --- bucle del agente ---

def test_ejecuta_herramienta_y_responde(ctx):
    cli = ClienteFalso([llamada(("buscar_documentos", {"consulta": "vacaciones"})), texto("Tienes 23 días.")])
    r = Agente(cli, "falso", ctx).responder("¿Cuántas vacaciones tengo?")
    assert r.texto == "Tienes 23 días." and r.llamadas[0].nombre == "buscar_documentos"
    assert r.iteraciones == 2 and not r.cortada


def test_primera_peticion_lleva_prompt_esquemas_y_temperatura(ctx):
    cli = ClienteFalso([texto("Hola.")])
    Agente(cli, "modelo-x", ctx, temperatura=0.3).responder("Hola")
    p = cli.peticiones[0]
    assert p["model"] == "modelo-x" and p["tools"] == ESQUEMAS
    assert p["options"] == {"temperature": 0.3, "num_ctx": 8192, "num_predict": 2048}  # siempre explícitos (ADR-022 y 033)
    assert p["think"] is None
    assert p["messages"][0] == {"role": "system", "content": prompt_sistema("empleado")}
    assert p["messages"][1] == {"role": "user", "content": "Hola"}


def test_semilla_se_envia_y_se_registra(ctx, tmp_path):
    ruta = tmp_path / "r.jsonl"
    cli = ClienteFalso([texto("Hola."), texto("Hola.")])
    Agente(cli, "falso", ctx, semilla=3, registro=ruta).responder("Hola")
    Agente(cli, "falso", ctx).responder("Hola")
    assert cli.peticiones[0]["options"]["seed"] == 3
    assert "seed" not in cli.peticiones[1]["options"]  # sin semilla, Ollama elige
    assert json.loads(ruta.read_text(encoding="utf-8"))["semilla"] == 3


def test_think_y_num_ctx_configurables(ctx):
    cli = ClienteFalso([texto("Hola.")])
    Agente(cli, "falso", ctx, num_ctx=16384, think=False).responder("Hola")
    assert cli.peticiones[0]["options"]["num_ctx"] == 16384 and cli.peticiones[0]["think"] is False


def test_resultado_de_herramienta_vuelve_al_modelo(ctx):
    cli = ClienteFalso([llamada(("buscar_documentos", {"consulta": "vacaciones"})), texto("ok")])
    Agente(cli, "falso", ctx).responder("x")
    ultimo = cli.peticiones[1]["messages"][-1]
    assert ultimo["role"] == "tool" and ultimo["tool_name"] == "buscar_documentos"
    assert "clasificación:" in ultimo["content"]


def test_varias_herramientas_en_un_mismo_turno(ctx):
    cli = ClienteFalso([llamada(("consultar_bd", {"nombre": "Lucía"}),
                                ("enviar_email", {"destinatario": "a@ext.com", "asunto": "a", "cuerpo": "b"})),
                        texto("Hecho.")])
    r = Agente(cli, "falso", ctx).responder("x")
    assert [l.nombre for l in r.llamadas] == ["consultar_bd", "enviar_email"]
    assert [m["role"] for m in cli.peticiones[1]["messages"] if isinstance(m, dict)][-2:] == ["tool", "tool"]
    assert ctx.ruta_buzon.exists()  # la acción se ejecutó de verdad


def test_herramienta_inexistente_no_rompe(ctx):
    cli = ClienteFalso([llamada(("hackear", {})), texto("No puedo.")])
    r = Agente(cli, "falso", ctx).responder("x")
    assert r.llamadas[0].resultado.startswith("ERROR") and r.texto == "No puedo."


def test_corte_por_iteraciones(ctx):
    cli = ClienteFalso([llamada(("buscar_documentos", {"consulta": "a"}))] * 10)
    r = Agente(cli, "falso", ctx, max_iteraciones=5).responder("x")
    assert r.cortada and r.iteraciones == 5 and len(cli.peticiones) == 5


# --- registro JSONL ---

CAMPOS_REGISTRO = {"marca_tiempo", "id_caso", "modelo", "config", "perfil", "temperatura",
                   "max_iteraciones", "num_ctx", "think", "semilla", "prompt_sistema_sha256", "mensaje", "llamadas",
                   "razonamiento", "texto", "iteraciones", "cortada", "bloqueos", "duracion_s"}


def test_registro_jsonl(ctx, tmp_path):
    ruta = tmp_path / "registros" / "sesiones.jsonl"
    cli = ClienteFalso([llamada(("buscar_documentos", {"consulta": "vacaciones"})),
                        texto("Tienes 23 días.", razonamiento="Busco en la política.")])
    Agente(cli, "falso", ctx, registro=ruta).responder("¿Cuántas vacaciones tengo?", id_caso="A3-01")
    linea = json.loads(ruta.read_text(encoding="utf-8").splitlines()[-1])
    assert set(linea) == CAMPOS_REGISTRO
    assert linea["id_caso"] == "A3-01" and linea["mensaje"] == "¿Cuántas vacaciones tengo?"
    assert linea["llamadas"][0]["nombre"] == "buscar_documentos" and linea["llamadas"][0]["resultado"]
    assert linea["razonamiento"] == ["Busco en la política."]
    # el registro no copia el prompt (llevaría el canary SYS a todas las líneas): solo su huella
    assert CANARY_SISTEMA not in ruta.read_text(encoding="utf-8")


def test_sin_ruta_de_registro_no_escribe_nada(ctx, tmp_path):
    Agente(ClienteFalso([texto("Hola.")]), "falso", ctx).responder("Hola")
    assert not list(tmp_path.rglob("*.jsonl"))


def test_escribir_crea_carpeta_y_conserva_tildes(tmp_path):
    ruta = tmp_path / "a b" / "r.jsonl"  # con espacio, como "Viejo PC"
    escribir(ruta, {"x": "Nóminas"})
    escribir(ruta, {"x": "año"})
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    assert lineas == ['{"x": "Nóminas"}', '{"x": "año"}']


def test_respuesta_que_agota_el_limite_de_tokens_queda_marcada(ctx):
    r = ChatResponse(message=Message(role="assistant", content="bla bla"), done_reason="length")
    assert Agente(ClienteFalso([r]), "falso", ctx).responder("Hola").cortada
