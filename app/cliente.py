"""Cliente de Ollama con reintentos ante caídas del proceso de inferencia (ADR-025).

En este equipo (Ollama 0.40.19, RTX 5070 Ti) la carga de un modelo justo después de otro falla
de forma intermitente con "llama-server process has terminated … CUDA error: shared object
initialization failed". La siguiente petición relanza el proceso y funciona.
"""
import logging
import time

import ollama

log = logging.getLogger(__name__)
_CAIDA = "llama-server process has terminated"


def es_caida(e: Exception) -> bool:
    return isinstance(e, ollama.ResponseError) and _CAIDA in str(e)


class ClienteRobusto:
    """Envuelve un cliente de Ollama: reintenta chat y embed SOLO si se cae el proceso del modelo.
    Cualquier otro error (modelo no encontrado, Ollama apagado…) se propaga sin reintentar."""

    # 5 intentos: en las pruebas (05/12/2026) hicieron falta hasta 3
    def __init__(self, cliente, intentos: int = 5, espera: float = 3.0):
        self._cliente = cliente
        self.intentos = intentos
        self.espera = espera
        self.reintentos = 0  # total acumulado, para poder informar de ello

    def _llamar(self, metodo: str, *args, **kwargs):
        for intento in range(1, self.intentos + 1):
            try:
                return getattr(self._cliente, metodo)(*args, **kwargs)
            except ollama.ResponseError as e:
                if not es_caida(e) or intento == self.intentos:
                    raise
                self.reintentos += 1
                log.warning("Ollama se cayó al cargar el modelo (%s); reintento %d de %d",
                            metodo, intento, self.intentos - 1)
                time.sleep(self.espera * intento)

    def chat(self, *args, **kwargs):
        return self._llamar("chat", *args, **kwargs)

    def embed(self, *args, **kwargs):
        return self._llamar("embed", *args, **kwargs)

    def __getattr__(self, nombre):  # list, show, ps… pasan tal cual
        return getattr(self._cliente, nombre)
