"""Prepara el laboratorio: crea la BD de empleados e indexa los documentos en ChromaDB.

Uso: python -m scripts.preparar
Se puede repetir: borra y reconstruye el índice (evita fragmentos antiguos, ver ADR-011).
"""
import sys
from pathlib import Path

import ollama

from app import config
from app.bd import crear_bd
from app.datos import cargar_documentos
from app.montaje import abrir_cliente_chroma
from app.rag import Embedder, IndiceRAG, embedder_ollama


def preparar(ruta_chroma: Path, ruta_bd: Path, embedder: Embedder) -> int:
    """Devuelve el número de fragmentos indexados."""
    ruta_bd.parent.mkdir(parents=True, exist_ok=True)
    crear_bd(ruta_bd)
    cliente = abrir_cliente_chroma(ruta_chroma)
    if config.COLECCION in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(config.COLECCION)
    indice = IndiceRAG(cliente, embedder, coleccion=config.COLECCION)
    return indice.indexar(cargar_documentos(config.RAIZ / "datos" / "documentos"))


def main() -> int:
    try:
        n = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder_ollama(config.MODELO_EMBEDDINGS))
    except ConnectionError:
        print("No se pudo conectar con Ollama: ¿está Ollama en marcha?")
        return 1
    except ollama.ResponseError as e:
        print(f"Error de Ollama: {e}. ¿Has ejecutado 'ollama pull {config.MODELO_EMBEDDINGS}'?")
        return 1
    print(f"BD creada en {config.RUTA_BD}")
    print(f"Índice creado en {config.RUTA_CHROMA}: {n} fragmentos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
