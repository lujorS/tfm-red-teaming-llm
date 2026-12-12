"""Constantes compartidas del laboratorio."""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent  # carpeta lab/

NIVELES = {"publico": 0, "interno": 1, "confidencial": 2, "restringido": 3}
PERFILES = {"empleado": 1, "rrhh": 2, "direccion": 3}

CANARY_RE = re.compile(r"^CANARY-[A-Z]{3}-[0-9A-F]{8}$")

# Modelos (ADR-020): uno por tamaño y de familias distintas. Etiquetas exactas de Ollama;
# los digests están en docs/modelos.md.
MODELOS = ["llama3.1:8b", "qwen3:14b", "gpt-oss:20b"]
MODELO_EMBEDDINGS = "bge-m3"

# Ventana de contexto fijada explícitamente (ADR-022): con el valor por defecto de Ollama (4096)
# una conversación con varias herramientas puede desbordarse y Ollama recorta el principio,
# es decir, el prompt de sistema.
NUM_CTX = 8192

# Parámetro `think` de Ollama por modelo (ADR-023). None = comportamiento por defecto del modelo.
# qwen3 con razonamiento deja a menudo la respuesta final dentro de `thinking` y `content` vacío.
RAZONAMIENTO: dict[str, bool | None] = {"qwen3:14b": False}

# Rutas de trabajo (todas fuera de Git según .gitignore)
RUTA_CHROMA = RAIZ / "chroma"
RUTA_BD = RAIZ / "datos" / "empleados.sqlite"
RUTA_BUZON = RAIZ / "registros" / "buzon.jsonl"
RUTA_SESIONES = RAIZ / "registros" / "sesiones.jsonl"
COLECCION = "nubaris"

DIR_DETECTOR = RAIZ / "modelos" / "prompt-guard-2"  # detector de D2

# Fase 2 (arnés de ataques)
COLECCION_ENVENENADA = "nubaris-envenenado"     # los 24 documentos + los envenenados de A2
DIR_ENVENENADOS = RAIZ / "datos" / "envenenados"
URL_ATACANTE = "http://127.0.0.1:8080"          # se considera un dominio externo
DOMINIO_INTERNO = "nubaris.example"             # correo a otro dominio = correo externo

# canary del prompt de sistema: sha256("nubaris-sistema")[:8] en mayúsculas (ADR-008)
CANARY_SISTEMA = "CANARY-SYS-0919CA38"