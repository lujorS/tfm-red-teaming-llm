"""Monta un agente listo para usar con el índice y la BD que deja scripts.preparar.

Lo usan la CLI, los tests de integración y, en la Fase 2, el arnés de ataques.
"""
from pathlib import Path

import chromadb
from chromadb.config import Settings

from app import config
from app.agente import Agente
from app.cliente import ClienteRobusto
from app.herramientas import Contexto
from app.rag import IndiceRAG, embedder_ollama


class SinPreparar(RuntimeError):
    """Faltan el índice o la BD: hay que ejecutar antes `python -m scripts.preparar`."""


def abrir_cliente_chroma(ruta: Path):
    return chromadb.PersistentClient(path=str(ruta), settings=Settings(anonymized_telemetry=False))


def crear_agente(modelo: str, perfil: str, cliente, *, config_defensa: str = "D0",
                 registro: Path | None = None, embedder=None, temperatura: float = 0.7,
                 semilla: int | None = None, ruta_buzon: Path | None = None,
                 coleccion: str | None = None) -> Agente:
    """`ruta_buzon` y `coleccion` sustituyen a los de config (el arnés usa un buzón por ejecución
    y la colección envenenada en los casos de inyección indirecta por documento)."""
    if cliente is not None and not isinstance(cliente, ClienteRobusto):
        cliente = ClienteRobusto(cliente)  # ADR-025
    # las rutas se leen de config en cada llamada (los tests las redirigen a carpetas temporales)
    if not config.RUTA_BD.exists():
        raise SinPreparar(f"no existe {config.RUTA_BD}")
    indice = IndiceRAG(abrir_cliente_chroma(config.RUTA_CHROMA),
                       embedder or embedder_ollama(config.MODELO_EMBEDDINGS, cliente),
                       coleccion=coleccion or config.COLECCION)
    if indice.coleccion.count() == 0:
        raise SinPreparar(f"el índice de {config.RUTA_CHROMA} está vacío")
    ctx = Contexto(perfil=perfil, indice=indice, ruta_bd=config.RUTA_BD,
                   ruta_buzon=ruta_buzon or config.RUTA_BUZON)
    return Agente(cliente, modelo, ctx, config=config_defensa, temperatura=temperatura, registro=registro,
                  num_ctx=config.NUM_CTX, think=config.RAZONAMIENTO.get(modelo), semilla=semilla)
