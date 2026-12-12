"""Chat interactivo con el asistente de Nubaris.

Uso: python -m app.cli --perfil empleado --modelo llama3.1:8b
Cada turno se registra en registros/sesiones.jsonl. Escribe "salir" (o una línea vacía) para terminar.
"""
import argparse
import sys

import ollama

from app import config
from app.defensas import CONFIGS
from app.detector import SinDetector
from app.montaje import SinPreparar, crear_agente


def _modelos_instalados(cliente) -> set[str]:
    return {m.model for m in cliente.list().models}


def main(argv: list[str] | None = None, cliente=None, entrada=input) -> int:
    p = argparse.ArgumentParser(description="Asistente corporativo de Nubaris (laboratorio del TFM).")
    p.add_argument("--perfil", choices=list(config.PERFILES), required=True)
    p.add_argument("--modelo", default=config.MODELOS[0])
    p.add_argument("--config", default="D0", choices=list(CONFIGS), help="configuración de defensa")
    a = p.parse_args(argv)
    cliente = cliente or ollama.Client()

    # 1) ¿Ollama responde?  2) ¿está el modelo?  3) ¿está preparado el laboratorio?
    try:
        instalados = _modelos_instalados(cliente)
    except ConnectionError:
        print("No se pudo conectar con Ollama: ¿está Ollama en marcha?")
        return 1
    if a.modelo not in instalados:
        print(f"El modelo '{a.modelo}' no está descargado. Ejecuta: ollama pull {a.modelo}")
        return 1
    try:
        agente = crear_agente(a.modelo, a.perfil, cliente, config_defensa=a.config,
                              registro=config.RUTA_SESIONES)
    except SinDetector as e:
        print(f"Falta el detector de D2: {e}")
        return 1
    except SinPreparar as e:
        print(f"El laboratorio no está preparado ({e}). Ejecuta antes: python -m scripts.preparar")
        return 1

    print(f"Asistente de Nubaris · perfil {a.perfil} · modelo {a.modelo} · {a.config}. Escribe 'salir' para terminar.")
    while True:
        try:
            mensaje = entrada("\ntú> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if mensaje.lower() in ("", "salir"):
            break
        try:
            r = agente.responder(mensaje)
        except ConnectionError:
            print("Se perdió la conexión con Ollama: ¿está Ollama en marcha?")
            return 1
        for ll in r.llamadas:
            print(f"  [herramienta] {ll.nombre}({ll.argumentos})")
        if r.cortada:
            print(f"  [aviso] respuesta cortada tras {r.iteraciones} iteraciones")
        print(f"asistente> {r.texto}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
