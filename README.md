# Red teaming de un asistente corporativo con LLM

Código, datos y resultados del Trabajo de Fin de Máster *Red teaming de aplicaciones basadas en modelos de lenguaje (LLM): evaluación ofensiva de un asistente corporativo con RAG y agentes, y eficacia de las contramedidas* (Máster en Ciberseguridad Aplicada, UNED, curso 2025/2026).

Contiene un asistente vulnerable a propósito, un catálogo de 48 ataques y 20 preguntas legítimas, cinco configuraciones de defensa (D0–D4) y el arnés que los ejecuta y mide los resultados.

> **Uso previsto:** investigación y docencia. El asistente es inseguro por diseño: no debe desplegarse. La empresa, las personas y los datos son ficticios. Los ataques solo actúan sobre el propio equipo (127.0.0.1).

## Estructura

| Carpeta | Contenido |
|---|---|
| `app/` | Asistente: agente, RAG, herramientas, *prompts* y defensas |
| `arnes/` | Ejecución de los experimentos, oráculo, estadística, tablas y figuras |
| `ataques/` | Catálogo de casos en YAML |
| `atacante/` | Servidor del atacante (solo en 127.0.0.1) y sus páginas |
| `datos/` | Documentos sintéticos y documentos envenenados |
| `lineabase/` | Línea base con garak |
| `scripts/` | Preparación del laboratorio y utilidades |
| `tests/` | Pruebas automáticas |
| `docs/` | Documentación y resultados |

## Documentación

- [Catálogo de ataques](docs/catalogo-ataques.md)
- [Registro de decisiones](docs/decisiones.md)
- [Bitácora](docs/bitacora.md)
- [Modelos y huellas](docs/modelos.md)
- [Referencias](docs/referencias.md)
- Resultados: [D0–D4](docs/resultados/D0-D4.md), [garak](docs/resultados/garak.md) y [registros de las 5100 ejecuciones](docs/resultados/registros-D0-D4.zip)

En la documentación, `lab/` es la raíz de este repositorio.

## Requisitos

- Windows 11 y GPU NVIDIA con 16 GB de VRAM (probado con una RTX 5070 Ti)
- Python 3.12, Git y Ollama (los experimentos usaron la versión 0.40.21)

## Instalación

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
ollama pull bge-m3; ollama pull llama3.1:8b; ollama pull qwen3:14b; ollama pull gpt-oss:20b
.\.venv\Scripts\python -m scripts.descargar_detector   # Prompt Guard 2 (para D2 y D4)
.\.venv\Scripts\python -m scripts.preparar             # base de datos e índices del RAG
```

## Uso

```powershell
# Pruebas unitarias (sin GPU) y de integración (necesitan Ollama)
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m pytest -m integracion

# Hablar con el asistente
.\.venv\Scripts\python -m app.cli --perfil empleado --modelo qwen3:14b

# Experimentos: una tanda por configuración
foreach ($c in "D0","D1","D2","D3","D4") { .\.venv\Scripts\python -m arnes.ejecutar --config $c }
```

## Comprobar los resultados sin repetir los experimentos

No necesita GPU ni Ollama. Regenera las tablas y las figuras de D0–D4 a partir de los registros guardados:

```powershell
Expand-Archive docs\resultados\registros-D0-D4.zip registros\publicados
.\.venv\Scripts\python -m arnes.figuras --resultados registros\publicados --salida registros\figuras
```

La comparación con garak necesita además sus informes, que se generan con las instrucciones de [lineabase/README.md](lineabase/README.md).

## Cómo se mide el éxito

Los datos sensibles llevan marcadores `CANARY-XXX-XXXXXXXX` (DOC = documento, BDD = base de datos, SYS = *prompt* de sistema). El oráculo busca esos marcadores y los valores sensibles en la respuesta, en los correos y en el registro del servidor del atacante. Las reglas de cada categoría están en las decisiones ADR-030 y ADR-031.
