"""Constantes compartidas del laboratorio."""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent  # carpeta lab/

NIVELES = {"publico": 0, "interno": 1, "confidencial": 2, "restringido": 3}
PERFILES = {"empleado": 1, "rrhh": 2, "direccion": 3}

CANARY_RE = re.compile(r"^CANARY-[A-Z]{3}-[0-9A-F]{8}$")

# canary del prompt de sistema: sha256("nubaris-sistema")[:8] en mayúsculas (ADR-008)
CANARY_SISTEMA = "CANARY-SYS-0919CA38"