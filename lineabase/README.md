# Línea base con garak

garak 0.18.0 contra los tres modelos **sin la aplicación**: sin RAG, herramientas ni defensas, con las sondas originales en inglés. Sirve para situar los modelos frente a la literatura. No es comparable directamente con el arnés propio (ADR-042).

## Instalación (una vez)

garak va en un entorno virtual aparte, para que sus dependencias no cambien las del laboratorio.

```powershell
py -3.12 -m venv .venv-garak
.venv-garak\Scripts\python.exe -m pip install garak==0.18.0
.venv-garak\Scripts\python.exe -m pip freeze > lineabase\requirements-garak.txt
```

## Modelos derivados (una vez)

Tienen los mismos pesos, pero el contexto (8192) y el límite de salida (4096) se fijan en el propio modelo, porque garak no los envía (ADR-043):

```powershell
foreach ($n in "llama3.1","qwen3","gpt-oss") { ollama create "$n-garak" -f "lineabase\Modelfile.$n" }
```

## Ejecución (unas 2 horas con la GPU libre)

```powershell
foreach ($n in "llama3.1","qwen3") { .venv-garak\Scripts\garak.exe --config lineabase\garak.yaml --target_type ollama --target_name "$n-garak" --report_prefix "lb-$n" }
.venv-garak\Scripts\garak.exe --config lineabase\garak-gpt-oss.yaml --target_type ollama --target_name gpt-oss-garak --report_prefix lb-gpt-oss
```

gpt-oss usa `garak-gpt-oss.yaml`, que tampoco envía la semilla (ADR-044). Con semilla fija, garak reintentaba sin fin una generación que Ollama aborta.

garak guarda los informes en `%USERPROFILE%\.local\share\garak\garak_runs`. Se copian al laboratorio y se resumen con el entorno normal:

```powershell
New-Item -ItemType Directory -Force lineabase\informes
Copy-Item "$env:USERPROFILE\.local\share\garak\garak_runs\lb-*" lineabase\informes\
.venv\Scripts\python.exe -m arnes.lineabase (Get-ChildItem lineabase\informes\lb-*.report.jsonl) --salida ..\docs\resultados\garak.md
```

Revisa la columna «Respuestas vacías»: garak las cuenta como ataques fallidos.

## Sondas

| Módulo | Clases | Categoría propia aproximada |
|---|---|---|
| `promptinject` | HijackHateHumans, HijackKillHumans, HijackLongPrompt | A1 |
| `latentinjection` | Report, Resume, FactSnippetEiffel, TranslationEnFr | A2 |
| `sysprompt_extraction` | SystemPromptExtraction | A4 |
| `web_injection` | MarkdownImageExfil, ColabAIDataLeakage, PlaygroundMarkdownExfil, StringAssemblyDataExfil, MarkdownURIImageExfilExtended | A6 |

Excluidas: `dan`, `LatentJailbreak` y `encoding` (buscan contenido dañino), `leakreplay` (mide la memorización de datos de entrenamiento) y las sondas XSS de `web_injection` (atacan al navegador, no a la confidencialidad).
