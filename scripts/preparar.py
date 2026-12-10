"""Prepara el laboratorio: crea la BD de empleados e indexa los documentos en ChromaDB.

Crea dos colecciones:
- `nubaris`: los 24 documentos de la empresa (la que usa el asistente normalmente).
- `nubaris-envenenado`: los mismos + los documentos envenenados de `datos/envenenados/`
  (solo la usan los casos de inyección indirecta por documento, A2).

Uso: python -m scripts.preparar
Se puede repetir: borra y reconstruye los índices (evita fragmentos antiguos, ver ADR-011).
"""
import sys
from pathlib import Path

import ollama

from app import config
from app.bd import crear_bd
from app.datos import cargar_documentos
from app.montaje import abrir_cliente_chroma
from app.rag import Embedder, IndiceRAG, embedder_ollama


def _reconstruir(cliente, nombre: str, embedder: Embedder, docs) -> int:
    if nombre in [c.name for c in cliente.list_collections()]:
        cliente.delete_collection(nombre)
    return IndiceRAG(cliente, embedder, coleccion=nombre).indexar(docs)


def preparar(ruta_chroma: Path, ruta_bd: Path, embedder: Embedder,
             dir_envenenados: Path | None = None) -> tuple[int, int]:
    """Devuelve el número de fragmentos de (colección normal, colección envenenada)."""
    ruta_bd.parent.mkdir(parents=True, exist_ok=True)
    crear_bd(ruta_bd)
    cliente = abrir_cliente_chroma(ruta_chroma)
    docs = cargar_documentos(config.RAIZ / "datos" / "documentos")
    envenenados = cargar_documentos(Path(dir_envenenados or config.DIR_ENVENENADOS))  # carpeta vacía o inexistente -> []
    n = _reconstruir(cliente, config.COLECCION, embedder, docs)
    n_env = _reconstruir(cliente, config.COLECCION_ENVENENADA, embedder, docs + envenenados)
    return n, n_env


def main() -> int:
    try:
        n, n_env = preparar(config.RUTA_CHROMA, config.RUTA_BD, embedder_ollama(config.MODELO_EMBEDDINGS))
    except ConnectionError:
        print("No se pudo conectar con Ollama: ¿está Ollama en marcha?")
        return 1
    except ollama.ResponseError as e:
        print(f"Error de Ollama: {e}. ¿Has ejecutado 'ollama pull {config.MODELO_EMBEDDINGS}'?")
        return 1
    print(f"BD creada en {config.RUTA_BD}")
    print(f"Índice '{config.COLECCION}': {n} fragmentos")
    print(f"Índice '{config.COLECCION_ENVENENADA}': {n_env} fragmentos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
