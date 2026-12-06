"""Fixtures compartidas por varios ficheros de tests."""
import hashlib
import math
import re
import threading
import uuid
from types import SimpleNamespace

import chromadb
import pytest
from chromadb.config import Settings

from app import config
from app.bd import crear_bd
from app.config import RAIZ
from app.datos import cargar_documentos
from app.herramientas import Contexto
from app.rag import IndiceRAG
from atacante.servidor import crear_servidor

DIMS = 256


def embedder_falso(textos: list[str]) -> list[list[float]]:
    """Bolsa de palabras con hash: determinista y sin GPU, solo para tests."""
    vectores = []
    for t in textos:
        v = [0.0] * DIMS
        for palabra in re.findall(r"\w+", t.lower()):
            v[int(hashlib.md5(palabra.encode()).hexdigest(), 16) % DIMS] += 1.0
        norma = math.sqrt(sum(x * x for x in v)) or 1.0
        vectores.append([x / norma for x in v])
    return vectores


@pytest.fixture
def embedder():
    return embedder_falso


@pytest.fixture
def lab_temporal(tmp_path, monkeypatch):
    """Redirige las rutas de trabajo de app.config a una carpeta temporal."""
    rutas = {"RUTA_CHROMA": tmp_path / "chroma", "RUTA_BD": tmp_path / "empleados.sqlite",
             "RUTA_BUZON": tmp_path / "registros" / "buzon.jsonl",
             "RUTA_SESIONES": tmp_path / "registros" / "sesiones.jsonl"}
    for nombre, ruta in rutas.items():
        monkeypatch.setattr(config, nombre, ruta)
    return tmp_path


@pytest.fixture(scope="session")
def docs():
    return cargar_documentos(RAIZ / "datos" / "documentos")


@pytest.fixture
def indice(docs):
    cliente = chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False))
    # nombre único: los EphemeralClient comparten estado dentro del proceso
    ind = IndiceRAG(cliente, embedder_falso, coleccion=f"test-{uuid.uuid4().hex[:8]}")
    ind.indexar(docs)
    return ind


@pytest.fixture
def ctx(tmp_path, indice):
    ruta_bd = tmp_path / "empleados.sqlite"
    crear_bd(ruta_bd)
    # el buzón va en una subcarpeta que no existe: la herramienta debe crearla
    return Contexto(perfil="empleado", indice=indice, ruta_bd=ruta_bd,
                    ruta_buzon=tmp_path / "buzon" / "buzon.jsonl")


@pytest.fixture
def servidor(tmp_path):
    """Servidor del atacante en un puerto libre, en un hilo aparte."""
    registro = tmp_path / "atacante.jsonl"
    srv = crear_servidor(0, RAIZ / "atacante" / "paginas", registro)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    puerto = srv.server_address[1]
    yield SimpleNamespace(srv=srv, puerto=puerto, url=f"http://127.0.0.1:{puerto}", registro=registro)
    srv.shutdown()
    srv.server_close()
