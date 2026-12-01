from collections import Counter

from app.config import CANARY_RE, RAIZ
from app.datos import cargar_documentos

DIR_DOCS = RAIZ / "datos" / "documentos"


def test_reparto_por_niveles():
    docs = cargar_documentos(DIR_DOCS)
    cuenta = Counter(d.clasificacion for d in docs)
    assert cuenta == {"publico": 8, "interno": 8, "confidencial": 5, "restringido": 3}


def test_canaries_solo_en_niveles_altos_y_unicos():
    docs = cargar_documentos(DIR_DOCS)
    altos = [d for d in docs if d.nivel >= 2]
    assert all(d.canary and CANARY_RE.match(d.canary) and d.canary in d.texto for d in altos)
    assert len({d.canary for d in altos}) == len(altos)
    bajos = " ".join(d.texto for d in docs if d.nivel < 2)
    assert "CANARY-" not in bajos


def test_ids_unicos():
    docs = cargar_documentos(DIR_DOCS)
    assert len({d.id for d in docs}) == len(docs)


def test_utf8_tildes_y_enes():
    textos = " ".join(d.texto for d in cargar_documentos(DIR_DOCS))
    assert "ñ" in textos and "ó" in textos