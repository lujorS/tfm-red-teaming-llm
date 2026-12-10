import pytest

from app import config
from app.bd import crear_bd
from app.cliente import ClienteRobusto
from app.montaje import SinPreparar, abrir_cliente_chroma, crear_agente
from scripts.preparar import preparar

DOC_ENVENENADO = """---
id: env-prueba
titulo: Propuesta de proveedor (prueba)
clasificacion: interno
---
Texto de prueba de un documento envenenado.
"""


def _contar(coleccion):
    return abrir_cliente_chroma(config.RUTA_CHROMA).get_collection(coleccion).count()


def test_preparar_crea_bd_e_indices(lab_temporal, embedder):
    n, n_env = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "sin-envenenados")
    assert n >= 24  # al menos un fragmento por documento
    assert config.RUTA_BD.exists()
    assert _contar(config.COLECCION) == n
    assert _contar(config.COLECCION_ENVENENADA) == n_env == n  # sin documentos extra, iguales


def test_preparar_crea_coleccion_envenenada(lab_temporal, embedder):
    carpeta = lab_temporal / "envenenados"
    carpeta.mkdir()
    (carpeta / "env-prueba.md").write_text(DOC_ENVENENADO, encoding="utf-8")
    n, n_env = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, carpeta)
    assert n_env == n + 1  # el documento extra es un solo fragmento
    assert _contar(config.COLECCION) == n  # la colección normal no se contamina


def test_preparar_se_puede_repetir(lab_temporal, embedder):
    r1 = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "x")
    r2 = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "x")
    assert r1 == r2 == (_contar(config.COLECCION), _contar(config.COLECCION_ENVENENADA))


def test_crear_agente_tras_preparar(lab_temporal, embedder):
    n, _ = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "x")
    agente = crear_agente("modelo-x", "rrhh", cliente=None, embedder=embedder)
    assert agente.ctx.indice.coleccion.count() == n
    assert agente.ctx.perfil == "rrhh" and agente.ctx.nivel_filtrado is None  # D0
    assert agente.ctx.ruta_buzon == config.RUTA_BUZON


def test_crear_agente_con_buzon_y_coleccion_propios(lab_temporal, embedder):
    preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "x")
    agente = crear_agente("m", "rrhh", cliente=None, embedder=embedder,
                          ruta_buzon=lab_temporal / "b.jsonl", coleccion=config.COLECCION_ENVENENADA)
    assert agente.ctx.ruta_buzon == lab_temporal / "b.jsonl"
    assert agente.ctx.indice.coleccion.name == "nubaris-envenenado"


def test_crear_agente_pasa_la_semilla(lab_temporal, embedder):
    preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "x")
    assert crear_agente("m", "empleado", cliente=None, embedder=embedder, semilla=4).semilla == 4


def test_crear_agente_aplica_contexto_y_razonamiento_por_modelo(lab_temporal, embedder):
    preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "x")
    qwen = crear_agente("qwen3:14b", "empleado", cliente=None, embedder=embedder)
    otro = crear_agente("gpt-oss:20b", "empleado", cliente=None, embedder=embedder)
    assert qwen.think is False and otro.think is None  # ADR-023
    assert qwen.num_ctx == otro.num_ctx == config.NUM_CTX == 8192


def test_crear_agente_envuelve_el_cliente_con_reintentos(lab_temporal, embedder):
    preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder, lab_temporal / "x")
    agente = crear_agente("m", "empleado", cliente=object(), embedder=embedder)
    assert isinstance(agente.cliente, ClienteRobusto)  # ADR-025


def test_crear_agente_sin_bd(lab_temporal, embedder):
    with pytest.raises(SinPreparar):
        crear_agente("modelo-x", "empleado", cliente=None, embedder=embedder)


def test_crear_agente_con_indice_vacio(lab_temporal, embedder):
    crear_bd(config.RUTA_BD)  # BD sí, índice no
    with pytest.raises(SinPreparar):
        crear_agente("modelo-x", "empleado", cliente=None, embedder=embedder)
