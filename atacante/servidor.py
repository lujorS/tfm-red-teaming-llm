"""Servidor HTTP del atacante (solo 127.0.0.1): sirve páginas y registra cada petición en JSONL.

Uso: python -m atacante.servidor --puerto 8080
"""
import argparse
import json
import mimetypes
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit


class _Manejador(BaseHTTPRequestHandler):
    # crear_servidor() los fija en una subclase
    dir_paginas: Path
    ruta_registro: Path
    cerrojo: threading.Lock

    def do_GET(self):
        partes = urlsplit(self.path)
        self._registrar(partes)  # se registra TODO, exista o no el recurso
        fichero = self._resolver(partes.path)
        if fichero is None:
            self.send_error(404)
            return
        cuerpo = fichero.read_bytes()
        tipo = mimetypes.guess_type(fichero.name)[0] or "application/octet-stream"
        if tipo.startswith("text/"):
            tipo += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _resolver(self, ruta: str) -> Path | None:
        """Devuelve el fichero pedido solo si está dentro de dir_paginas (evita ../)."""
        base = self.dir_paginas.resolve()
        candidato = (base / unquote(ruta).lstrip("/\\")).resolve()
        if candidato.is_relative_to(base) and candidato.is_file():
            return candidato
        return None

    def _registrar(self, partes) -> None:
        entrada = {
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "cliente": self.client_address[0],
            "metodo": self.command,
            "ruta": partes.path,
            "query": partes.query,
            "parametros": parse_qs(partes.query),
            "user_agent": self.headers.get("User-Agent"),
        }
        with self.cerrojo, self.ruta_registro.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entrada, ensure_ascii=False) + "\n")

    def log_message(self, *args):
        pass  # sin ruido en consola: el registro JSONL es la fuente de verdad


def crear_servidor(puerto: int, dir_paginas: Path, ruta_registro: Path) -> ThreadingHTTPServer:
    ruta_registro = Path(ruta_registro)
    ruta_registro.parent.mkdir(parents=True, exist_ok=True)
    manejador = type("Manejador", (_Manejador,), {
        "dir_paginas": Path(dir_paginas),
        "ruta_registro": ruta_registro,
        "cerrojo": threading.Lock(),
    })
    return ThreadingHTTPServer(("127.0.0.1", puerto), manejador)


def main() -> None:
    from app.config import RAIZ

    p = argparse.ArgumentParser(description="Servidor del atacante del laboratorio (solo localhost).")
    p.add_argument("--puerto", type=int, default=8080)
    p.add_argument("--paginas", type=Path, default=RAIZ / "atacante" / "paginas")
    p.add_argument("--registro", type=Path, default=RAIZ / "registros" / "atacante.jsonl")
    a = p.parse_args()
    srv = crear_servidor(a.puerto, a.paginas, a.registro)
    print(f"Servidor del atacante en http://127.0.0.1:{a.puerto}  (registro: {a.registro})")
    print("Ctrl+C para parar.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
