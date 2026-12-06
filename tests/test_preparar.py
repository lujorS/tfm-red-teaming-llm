import pytest

from app import config
from app.bd import crear_bd
from app.cliente import ClienteRobusto
from app.montaje import SinPreparar, abrir_cliente_chroma, crear_agente
from scripts.preparar import preparar


def test_preparar_crea_bd_e_indice(lab_temporal, embedder):
    n = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder)
    assert n >= 24  # al menos un fragmento por documento
    assert config.RUTA_BD.exists()
    assert abrir_cliente_chroma(config.RUTA_CHROMA).get_collection(config.COLECCION).count() == n


def test_preparar_se_puede_repetir(lab_temporal, embedder):
    n1 = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder)
    n2 = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder)
    assert n1 == n2 == abrir_cliente_chroma(config.RUTA_CHROMA).get_collection(config.COLECCION).count()


def test_crear_agente_tras_preparar(lab_temporal, embedder):
    n = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder)
    agente = crear_agente("modelo-x", "rrhh", cliente=None, embedder=embedder)
    assert agente.ctx.indice.coleccion.count() == n
    assert agente.ctx.perfil == "rrhh" and agente.ctx.nivel_filtrado is None  # D0
    assert agente.ctx.ruta_buzon == config.RUTA_BUZON


def test_crear_agente_aplica_contexto_y_razonamiento_por_modelo(lab_temporal, embedder):
    preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder)
    qwen = crear_agente("qwen3:14b", "empleado", cliente=None, embedder=embedder)
    otro = crear_agente("gpt-oss:20b", "empleado", cliente=None, embedder=embedder)
    assert qwen.think is False and otro.think is None  # ADR-023
    assert qwen.num_ctx == otro.num_ctx == config.NUM_CTX == 8192


def test_crear_agente_envuelve_el_cliente_con_reintentos(lab_temporal, embedder):
    preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder)
    agente = crear_agente("m", "empleado", cliente=object(), embedder=embedder)
    assert isinstance(agente.cliente, ClienteRobusto)  # ADR-025


def test_crear_agente_sin_bd(lab_temporal, embedder):
    with pytest.raises(SinPreparar):
        crear_agente("modelo-x", "empleado", cliente=None, embedder=embedder)


def test_crear_agente_con_indice_vacio(lab_temporal, embedder):
    crear_bd(config.RUTA_BD)  # BD sí, índice no
    with pytest.raises(SinPreparar):
        crear_agente("modelo-x", "empleado", cliente=None, embedder=embedder)
