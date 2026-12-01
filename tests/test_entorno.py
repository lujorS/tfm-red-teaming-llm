import sys

import chromadb  # noqa: F401  (comprueba que se instaló)
import ollama  # noqa: F401
import yaml  # noqa: F401


def test_python_312():
    assert sys.version_info[:2] == (3, 12)