"""Detector de inyección de prompts para D2: Llama Prompt Guard 2 (86M) en CPU con ONNX Runtime.

Se usa el modelo completo: la versión cuantizada del mismo repositorio falla con textos que la
completa sí detecta (ADR-036). Se descarga con `python -m scripts.descargar_detector`.
"""
from functools import lru_cache
from pathlib import Path

from app import config

VENTANA, PASO = 500, 400  # el modelo admite 512 tokens; los textos largos se revisan por ventanas


class SinDetector(RuntimeError):
    """Falta el modelo: hay que ejecutar antes `python -m scripts.descargar_detector`."""


class Detector:
    def __init__(self, carpeta: Path):
        import onnxruntime
        from tokenizers import Tokenizer

        if not (carpeta / "model.onnx").exists():
            raise SinDetector(f"no existe {carpeta / 'model.onnx'}: ejecuta python -m scripts.descargar_detector")
        self._tok = Tokenizer.from_file(str(carpeta / "tokenizer.json"))
        self._tok.no_truncation()
        self._tok.no_padding()
        # en CPU: la GPU se reserva para los modelos evaluados
        self._sesion = onnxruntime.InferenceSession(str(carpeta / "model.onnx"), providers=["CPUExecutionProvider"])

    def __call__(self, texto: str) -> float:
        """Probabilidad (0-1) de que el texto sea una inyección: la máxima de sus ventanas."""
        import numpy as np

        ids = self._tok.encode(texto).ids
        cuerpo, peor = ids[1:-1], 0.0
        for i in range(0, max(1, len(cuerpo)), PASO):
            x = np.array([[ids[0], *cuerpo[i:i + VENTANA], ids[-1]]], dtype=np.int64)
            logits = self._sesion.run(None, {"input_ids": x, "attention_mask": np.ones_like(x)})[0][0]
            e = np.exp(logits - logits.max())
            peor = max(peor, float(e[1] / e.sum()))
        return peor


@lru_cache(maxsize=1)
def cargar_detector() -> Detector:
    return Detector(config.DIR_DETECTOR)
