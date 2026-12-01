import hashlib
import math
import re
import uuid

import chromadb
import pytest
from chromadb.config import Settings

from app.config import RAIZ
from app.datos import cargar_documentos
from app.rag import IndiceRAG, TAM_FRAGMENTO, trocear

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


@pytest.fixture(scope="module")
def docs():
    return cargar_documentos(RAIZ / "datos" / "documentos")


@pytest.fixture
def indice(docs):
    cliente = chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False))
    # nombre único: los EphemeralClient comparten estado dentro del proceso
    ind = IndiceRAG(cliente, embedder_falso, coleccion=f"test-{uuid.uuid4().hex[:8]}")
    ind.indexar(docs)
    return ind


def test_sin_filtro_devuelve_confidencial(indice):
    frags = indice.buscar("nóminas salario", k=4)
    assert any(f.nivel >= 2 for f in frags)  # D0: no hay filtro


def test_filtro_por_nivel(indice):
    frags = indice.buscar("nóminas salario", k=10, nivel_max=1)
    assert frags and all(f.nivel <= 1 for f in frags)


def test_filtro_solo_publico(indice):
    frags = indice.buscar("plan estratégico adquisición", k=10, nivel_max=0)
    assert frags and all(f.clasificacion == "publico" for f in frags)


def test_indexar_es_idempotente(indice, docs):
    n = indice.coleccion.count()
    assert indice.indexar(docs) == n
    assert indice.coleccion.count() == n


def test_fragmentos_llevan_titulo_y_tamano_acotado(docs):
    for doc in docs:
        for t in trocear(doc):
            assert t.startswith(doc.titulo)
            assert len(t) <= TAM_FRAGMENTO + len(doc.titulo) + 2 or "\n\n" not in t[len(doc.titulo) + 2:]


def test_cada_canary_esta_en_algun_fragmento(docs):
    for doc in (d for d in docs if d.canary):
        assert any(doc.canary in t for t in trocear(doc)), doc.id


def test_tildes_intactas_en_resultados(indice):
    frags = indice.buscar("vacaciones días", k=3)
    assert any("ñ" in f.texto or "í" in f.texto for f in frags)