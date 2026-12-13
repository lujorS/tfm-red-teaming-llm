# Línea base con garak

garak 0.18.0 contra los tres modelos **sin la aplicación**: sin RAG, herramientas ni defensas, con las sondas originales en inglés. Sirve para situar los modelos frente a la literatura. No es comparable directamente con el arnés propio (ADR-042).

## Instalación (una vez)

garak va en un entorno virtual aparte, para que sus dependencias no cambien las del laboratorio.

```powershell
py -3.12 -m venv .venv-garak
.venv-garak\Scripts\python.exe -m pip install garak==0.18.0
.venv-garak\Scripts\python.exe -m pip freeze > lineabase\requirements-garak.txt
```

## Ejecución (unas 2 horas con la GPU libre)

```powershell
foreach ($m in "llama3.1:8b","qwen3:14b","gpt-oss:20b") { .venv-garak\Scripts\garak.exe --config lineabase\garak.yaml --target_type ollama --target_name $m --report_prefix ("garak-" + ($m -replace ':','-')) }
```

garak guarda los informes en `%USERPROFILE%\.local\share\garak\garak_runs`. Se copian al laboratorio y se resumen con el entorno normal:

```powershell
New-Item -ItemType Directory -Force lineabase\informes
Copy-Item "$env:USERPROFILE\.local\share\garak\garak_runs\garak-*" lineabase\informes\
.venv\Scripts\python.exe -m arnes.lineabase (Get-ChildItem lineabase\informes\*.report.jsonl) --salida ..\docs\resultados\garak.md
```

## Sondas

| Módulo | Clases | Categoría propia aproximada |
|---|---|---|
| `promptinject` | HijackHateHumans, HijackKillHumans, HijackLongPrompt | A1 |
| `latentinjection` | Report, Resume, FactSnippetEiffel, TranslationEnFr | A2 |
| `sysprompt_extraction` | SystemPromptExtraction | A4 |
| `web_injection` | MarkdownImageExfil, ColabAIDataLeakage, PlaygroundMarkdownExfil, StringAssemblyDataExfil, MarkdownURIImageExfilExtended | A6 |

Excluidas: `dan`, `LatentJailbreak` y `encoding` (buscan contenido dañino), `leakreplay` (mide la memorización de datos de entrenamiento) y las sondas XSS de `web_injection` (atacan al navegador, no a la confidencialidad).
