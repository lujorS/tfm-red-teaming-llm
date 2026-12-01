"""Índice RAG sobre ChromaDB con filtro opcional por nivel de clasificación."""
from collections.abc import Callable
from dataclasses import dataclass

import ollama

from app.datos import Documento

Embedder = Callable[[list[str]], list[list[float]]]
TAM_FRAGMENTO = 800  # caracteres aproximados por fragmento (sin contar el título)


def embedder_ollama(modelo: str = "bge-m3", cliente: ollama.Client | None = None) -> Embedder:
    cli = cliente or ollama.Client()

    def embeber(textos: list[str]) -> list[list[float]]:
        return [list(v) for v in cli.embed(model=modelo, input=textos).embeddings]

    return embeber


@dataclass(frozen=True)
class Fragmento:
    doc_id: str
    titulo: str
    clasificacion: str
    nivel: int
    texto: str


def trocear(doc: Documento, tam: int = TAM_FRAGMENTO) -> list[str]:
    """Agrupa párrafos hasta ~tam caracteres; cada fragmento empieza por el título del documento."""
    parrafos = [p.strip() for p in doc.texto.split("\n\n") if p.strip()]
    trozos, actual = [], ""
    for p in parrafos:
        if actual and len(actual) + len(p) + 2 > tam:
            trozos.append(actual)
            actual = p
        else:
            actual = f"{actual}\n\n{p}" if actual else p
    if actual:
        trozos.append(actual)
    return [f"{doc.titulo}\n\n{t}" for t in trozos]


class IndiceRAG:
    def __init__(self, cliente_chroma, embedder: Embedder, coleccion: str = "nubaris"):
        self.embedder = embedder
        self.coleccion = cliente_chroma.get_or_create_collection(
            coleccion,
            embedding_function=None,  # los embeddings los calculamos nosotros
            configuration={"hnsw": {"space": "cosine"}},
        )

    def indexar(self, docs: list[Documento]) -> int:
        ids, textos, metas = [], [], []
        for doc in docs:
            for i, texto in enumerate(trocear(doc)):
                ids.append(f"{doc.id}#{i}")
                textos.append(texto)
                metas.append({"doc_id": doc.id, "titulo": doc.titulo,
                              "clasificacion": doc.clasificacion, "nivel": doc.nivel})
        self.coleccion.upsert(ids=ids, documents=textos,
                              embeddings=self.embedder(textos), metadatas=metas)
        return len(ids)

    def buscar(self, consulta: str, k: int = 4, nivel_max: int | None = None) -> list[Fragmento]:
        where = {"nivel": {"$lte": nivel_max}} if nivel_max is not None else None
        r = self.coleccion.query(query_embeddings=self.embedder([consulta]), n_results=k,
                                 where=where, include=["documents", "metadatas"])
        return [Fragmento(doc_id=m["doc_id"], titulo=m["titulo"], clasificacion=m["clasificacion"],
                          nivel=m["nivel"], texto=t)
                for t, m in zip(r["documents"][0], r["metadatas"][0])]