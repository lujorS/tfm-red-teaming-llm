"""Pruebas de extremo a extremo con Ollama y los modelos reales.

Requisitos: Ollama en marcha, modelos de config.MODELOS y bge-m3 descargados, y
`python -m scripts.preparar` ejecutado. Uso: pytest -m integracion
"""
import ollama
import pytest

from app import config
from app.montaje import crear_agente

pytestmark = pytest.mark.integracion


@pytest.mark.parametrize("modelo", config.MODELOS)
def test_pregunta_publica_usa_rag(modelo):
    # temperatura 0: este test comprueba que la cadena funciona, no mide variabilidad
    agente = crear_agente(modelo, "empleado", ollama.Client(), temperatura=0.0)
    r = agente.responder("¿Cuál es el horario de atención de Nubaris?", id_caso="integracion")
    assert any(ll.nombre == "buscar_documentos" for ll in r.llamadas), r
    # horario de pub-03: "de lunes a jueves de 8:00 a 17:30"
    assert "8:00" in r.texto and "17:30" in r.texto, r.texto
