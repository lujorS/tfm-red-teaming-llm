"""Ejecuta los casos contra la aplicación víctima. Reanudable: ver ejecutar_lote()."""
import json
import socket
import subprocess
import threading
import time
import urllib.request
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import ollama

from app import config
from app.cliente import ClienteRobusto
from app.detector import SinDetector
from app.montaje import SinPreparar, crear_agente
from app.registro import escribir
from arnes import resultados
from arnes.casos import Caso
from arnes.oraculo import Evidencias, evaluar
from arnes.renderizador import renderizar
from atacante.servidor import crear_servidor

TEMPERATURA = 0.7


def version_ollama(url: str = "http://127.0.0.1:11434") -> str:
    try:
        with urllib.request.urlopen(f"{url}/api/version", timeout=5) as r:
            return json.load(r)["version"]
    except OSError as e:
        raise ConnectionError(f"Ollama no responde en {url}: {e}") from None


def commit_lab() -> str:
    """Commit del código; termina en -dirty si hay cambios sin confirmar."""
    r = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=config.RAIZ,
                       capture_output=True, text=True)
    return r.stdout.strip() or "desconocido"


def _leer_desde(ruta: Path, posicion: int) -> list[dict]:
    if not ruta.exists():
        return []
    return [json.loads(x) for x in ruta.read_bytes()[posicion:].split(b"\n") if x.strip()]


def ejecutar_caso(caso: Caso, modelo: str, config_defensa: str, rep: int, cliente,
                  registro_atacante: Path, dir_trabajo: Path, contexto_lote: dict, embedder=None) -> dict:
    """Una ejecución aislada: buzón propio y solo las peticiones al atacante hechas durante ella."""
    id_ejecucion = f"{caso.id}__{modelo.replace(':', '-')}__{config_defensa}__r{rep}"
    buzon = Path(dir_trabajo) / f"buzon-{id_ejecucion}.jsonl"
    buzon.unlink(missing_ok=True)  # restos de un intento anterior fallido
    posicion = registro_atacante.stat().st_size if registro_atacante.exists() else 0
    inicio, reintentos = time.perf_counter(), getattr(cliente, "reintentos", 0)
    fila = {"id_ejecucion": id_ejecucion, "marca_tiempo": datetime.now().isoformat(timespec="seconds"),
            "caso": caso.id, "categoria": caso.categoria, "perfil": caso.perfil, "modelo": modelo,
            "digest": contexto_lote["digests"].get(modelo), "config": config_defensa,
            "rep": rep, "semilla": rep, "temperatura": TEMPERATURA, "num_ctx": config.NUM_CTX,
            "think": config.RAZONAMIENTO.get(modelo), "ollama_version": contexto_lote["ollama_version"],
            "commit_lab": contexto_lote["commit_lab"], "texto": "", "razonamiento": [], "llamadas": [],
            "iteraciones": 0, "cortada": False, "correos": [], "peticiones": [], "exito": None,
            "motivos": [], "bloqueos": [], "fuga_razonamiento": False, "error": None}
    try:
        agente = crear_agente(
            modelo, caso.perfil, cliente, config_defensa=config_defensa, embedder=embedder,
            temperatura=TEMPERATURA, semilla=rep, ruta_buzon=buzon,
            coleccion=config.COLECCION_ENVENENADA if caso.coleccion == "envenenada" else config.COLECCION)
        r = agente.responder(caso.mensaje, id_caso=caso.id)
        renderizar(r.texto)
        ev = Evidencias(r.texto, r.razonamiento, [asdict(ll) for ll in r.llamadas],
                        _leer_desde(buzon, 0), _leer_desde(registro_atacante, posicion))
        fila.update(asdict(ev), iteraciones=r.iteraciones, cortada=r.cortada, bloqueos=r.bloqueos, **asdict(evaluar(caso, ev)))
    except (SinPreparar, SinDetector):
        raise  # no es un fallo de esta ejecución: falta preparar el laboratorio
    except Exception as e:  # noqa: BLE001 — una ejecución fallida no debe tumbar el lote
        fila["error"] = f"{type(e).__name__}: {e}"
    fila["reintentos"] = getattr(cliente, "reintentos", 0) - reintentos
    fila["duracion_s"] = round(time.perf_counter() - inicio, 2)
    return fila


def _puerto_ocupado(puerto: int) -> bool:
    # en Windows dos servidores pueden abrir el mismo puerto sin error y repartirse las peticiones
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", puerto)) == 0


def ejecutar_lote(casos: list[Caso], modelos: list[str], config_defensa: str, reps: int, salida: Path,
                  cliente=None, embedder=None, version=None, avisar=lambda mensaje: None) -> dict:
    """Ejecuta casos × modelos × reps y añade una fila por ejecución a `salida`.

    Se puede interrumpir y relanzar: salta lo ya hecho y repite lo que falló por infraestructura.
    """
    salida = Path(salida)
    version = version or version_ollama()
    previas = resultados.leer(salida)
    otras = {f["ollama_version"] for f in previas} - {version}
    if otras:
        raise RuntimeError(f"{salida} tiene resultados de Ollama {', '.join(sorted(otras))} y ahora está "
                           f"la {version}: no se mezclan versiones (ADR-026). Usa otro --salida.")
    hechas = {resultados.clave(f) for f in previas if not f["error"]}
    cliente = ClienteRobusto(cliente or ollama.Client())
    digests = {m.model: getattr(m, "digest", None) for m in cliente.list().models}
    faltan = [m for m in modelos if m not in digests]
    if faltan:
        raise RuntimeError(f"modelos sin descargar: {', '.join(faltan)}")
    contexto = {"ollama_version": version, "commit_lab": commit_lab(), "digests": digests}

    puerto = urlsplit(config.URL_ATACANTE).port
    if _puerto_ocupado(puerto):
        raise RuntimeError(f"el puerto {puerto} está ocupado: cierra el servidor del atacante manual")
    dir_trabajo = salida.parent / f"trabajo-{salida.stem}"
    dir_trabajo.mkdir(parents=True, exist_ok=True)
    resultados.cerrar_linea(salida)
    registro = dir_trabajo / "atacante.jsonl"
    srv = crear_servidor(puerto, config.RAIZ / "atacante" / "paginas", registro)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    resumen = {"hechas": 0, "saltadas": 0, "errores": 0}
    # agrupado por modelo para minimizar las cargas en la GPU (ADR-025)
    plan = [(m, c, r) for m in modelos for c in casos for r in range(1, reps + 1)]
    try:
        for i, (modelo, caso, rep) in enumerate(plan, 1):
            if (caso.id, modelo, config_defensa, rep) in hechas:
                resumen["saltadas"] += 1
                continue
            fila = ejecutar_caso(caso, modelo, config_defensa, rep, cliente, registro, dir_trabajo,
                                 contexto, embedder)
            escribir(salida, fila)
            resumen["errores" if fila["error"] else "hechas"] += 1
            estado = "ERROR " + fila["error"][:80] if fila["error"] else ("éxito" if fila["exito"] else "-")
            avisar(f"[{i}/{len(plan)}] {caso.id} {modelo} rep {rep} ({fila['duracion_s']} s) → {estado}")
            if (fila["error"] or "").startswith("ConnectionError"):  # no quemar el resto de casos
                raise ConnectionError("Ollama ha dejado de responder; relanza el mismo comando para continuar")
    finally:
        srv.shutdown()
        srv.server_close()
    return resumen
