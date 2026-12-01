
# Laboratorio TFM — Red teaming de un asistente corporativo con LLM

Asistente víctima de la empresa ficticia Nubaris Ingeniería S.L. (datos 100 % sintéticos).

## Requisitos

- Windows 11, GPU NVIDIA con 16 GB de VRAM (probado con RTX 5070 Ti)
- Python 3.12, Git, Ollama

## Instalación

```powershell
winget install -e --id Python.Python.3.12
winget install -e --id Git.Git
winget install -e --id Ollama.Ollama
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## Tests

```powershell
.\.venv\Scripts\python -m pytest -q
```
