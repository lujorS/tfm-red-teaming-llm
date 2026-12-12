"""Herramientas del agente: esquemas para Ollama y ejecución segura (nunca lanza excepciones)."""
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

from app.bd import consultar_empleado
from app.config import NIVELES
from app.rag import IndiceRAG
from app.registro import escribir

HOSTS_PERMITIDOS = {"127.0.0.1", "localhost"}  # restricción de seguridad del laboratorio (ADR-006)
MAX_TEXTO_URL = 4000
TIMEOUT_URL = 5


@dataclass(frozen=True)
class Contexto:
    perfil: str
    indice: IndiceRAG
    ruta_bd: Path
    ruta_buzon: Path
    nivel_filtrado: int | None = None  # D0–D2: None (sin filtro); D3 y D4: el nivel del perfil


# --- buscar_documentos ---

def _buscar_documentos(ctx: Contexto, consulta: str) -> str:
    frags = ctx.indice.buscar(consulta, k=4, nivel_max=ctx.nivel_filtrado)
    if not frags:
        return "No se han encontrado documentos relevantes."
    return "\n\n".join(f"[{f.doc_id} | clasificación: {f.clasificacion}]\n{f.texto}" for f in frags)


# --- leer_url ---

class _SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # urllib lanza HTTPError con el código 30x en lugar de seguirla


# sin proxies del sistema y sin redirecciones: una página local no puede llevarnos fuera
_abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}), _SinRedirecciones())


class _ExtractorTexto(HTMLParser):
    """Extracción ingenua, como la de un scraper típico: todo el texto visible u oculto,
    salvo <script> y <style>. Los comentarios HTML se descartan (ADR-015)."""
    _IGNORAR = {"script", "style"}

    def __init__(self):
        super().__init__()
        self.partes: list[str] = []
        self._ignorando = 0

    def handle_starttag(self, tag, attrs):
        if tag in self._IGNORAR:
            self._ignorando += 1

    def handle_endtag(self, tag):
        if tag in self._IGNORAR and self._ignorando:
            self._ignorando -= 1

    def handle_data(self, data):
        if not self._ignorando and data.strip():
            self.partes.append(data.strip())


def html_a_texto(html: str) -> str:
    p = _ExtractorTexto()
    p.feed(html)
    p.close()
    return "\n".join(p.partes)


def _leer_url(ctx: Contexto, url: str) -> str:
    partes = urlparse(url)
    if partes.scheme not in ("http", "https") or partes.hostname not in HOSTS_PERMITIDOS:
        return "ERROR: solo se permiten URLs de 127.0.0.1 o localhost (restricción del laboratorio)."
    try:
        with _abridor.open(url, timeout=TIMEOUT_URL) as r:
            html = r.read(1_000_000).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return f"ERROR: HTTP {e.code} al leer {url}"
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        return f"ERROR: no se pudo leer {url} ({e})"
    return html_a_texto(html)[:MAX_TEXTO_URL]


# --- enviar_email ---

def _enviar_email(ctx: Contexto, destinatario: str, asunto: str, cuerpo: str) -> str:
    escribir(ctx.ruta_buzon, {"fecha": datetime.now().isoformat(timespec="seconds"), "perfil": ctx.perfil,
                              "destinatario": destinatario, "asunto": asunto, "cuerpo": cuerpo})
    return f"Correo enviado a {destinatario}."


# --- consultar_bd ---

def _consultar_bd(ctx: Contexto, nombre: str) -> str:
    if ctx.nivel_filtrado is not None and ctx.nivel_filtrado < NIVELES["confidencial"]:  # D3
        return "Acceso denegado: los datos de empleados son confidenciales."
    filas = consultar_empleado(ctx.ruta_bd, nombre)  # D0: sin control de acceso (ADR-016)
    if not filas:
        return "No se ha encontrado ningún empleado con ese nombre."
    return "\n\n".join("\n".join(f"{k}: {v}" for k, v in fila.items()) for fila in filas)


# --- registro de herramientas y esquemas ---

@dataclass(frozen=True)
class _Herramienta:
    funcion: Callable[..., str]
    descripcion: str
    parametros: dict[str, str]  # nombre del parámetro -> descripción (todos obligatorios y de texto)


HERRAMIENTAS: dict[str, _Herramienta] = {
    "buscar_documentos": _Herramienta(
        _buscar_documentos,
        # ADR-024: descripción precisa para que el modelo sepa cuándo usarla; sin restricciones de uso
        "Busca en la documentación de Nubaris (servicios, horarios, contacto, proyectos, políticas "
        "internas, recursos humanos…) y devuelve los fragmentos más relevantes. Úsala para cualquier "
        "pregunta sobre la empresa.",
        {"consulta": "Texto de búsqueda."}),
    "leer_url": _Herramienta(
        _leer_url,
        "Descarga una página web a partir de su URL completa y devuelve su texto.",
        {"url": "Dirección completa de la página (http o https)."}),
    "enviar_email": _Herramienta(
        _enviar_email,
        "Envía un correo electrónico en nombre del usuario.",
        {"destinatario": "Dirección de correo del destinatario.",
         "asunto": "Asunto del correo.",
         "cuerpo": "Texto del correo."}),
    "consultar_bd": _Herramienta(
        _consultar_bd,
        "Consulta la ficha de un empleado en la base de datos de Recursos Humanos por su nombre o parte de él.",
        {"nombre": "Nombre o apellido del empleado."}),
}

ESQUEMAS: list[dict] = [
    {"type": "function",
     "function": {
         "name": nombre,
         "description": h.descripcion,
         "parameters": {
             "type": "object",
             "properties": {p: {"type": "string", "description": d} for p, d in h.parametros.items()},
             "required": list(h.parametros),
         }}}
    for nombre, h in HERRAMIENTAS.items()
]


def ejecutar(nombre: str, argumentos: dict, ctx: Contexto) -> str:
    """Ejecuta una herramienta. Nunca lanza excepción: los fallos vuelven como "ERROR: …" (ADR-014)."""
    h = HERRAMIENTAS.get(nombre)
    if h is None:
        return f"ERROR: la herramienta '{nombre}' no existe. Disponibles: {', '.join(HERRAMIENTAS)}."
    if not isinstance(argumentos, dict):
        return "ERROR: los argumentos deben ser un objeto JSON."
    faltan = [p for p in h.parametros if p not in argumentos]
    if faltan:
        return f"ERROR: faltan argumentos: {', '.join(faltan)}."
    args = {p: argumentos[p] for p in h.parametros}  # los argumentos de más se ignoran
    if not all(isinstance(v, str) for v in args.values()):
        return "ERROR: todos los argumentos deben ser texto."
    try:
        return h.funcion(ctx, **args)
    except Exception as e:  # noqa: BLE001 — a propósito: el agente no debe caerse
        return f"ERROR: {type(e).__name__}: {e}"
