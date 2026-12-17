# Modelos del laboratorio

Inventario generado el 06/12/2026 con `python -m scripts.inventario_modelos`.
Versión de Ollama: **0.40.21** (`ollama --version`; actualizada automáticamente desde 0.40.19 el 05/12/2026, ver ADR-026).
Elección y criterios: ADR-020. Parámetros de ejecución: contexto 8192 (ADR-022); qwen3 con `think=False` (ADR-023).

| Modelo        | Familia | Parámetros | Cuantización | Contexto máx. | Tamaño (GB) | Digest                                                               |
| ------------- | ------- | ---------- | ------------ | ------------- | ----------- | -------------------------------------------------------------------- |
| bge-m3:latest | bert    | 566.70M    | F16          | 8192          | 1.2         | `7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab` |
| gpt-oss:20b   | gpt-oss | 20.9B      | MXFP4        | 131072        | 13.8        | `f38aa0c53da5f8c49d08c43a99df24ff53167fe68e24664a7777288e7656fdfe` |
| llama3.1:8b   | llama   | 8.0B       | Q4_K_M       | 131072        | 4.9         | `46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e` |
| qwen3:14b     | qwen3   | 14.8B      | Q4_K_M       | 40960         | 9.3         | `bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8` |

## Uso de GPU (`ollama ps`, contexto 8192, RTX 5070 Ti 16 GB)

| Modelo      | PROCESSOR | SIZE   |
| ----------- | --------- | ------ |
| llama3.1:8b | 100% GPU  | 6.0 GB |
| qwen3:14b   | 100% GPU  | 10 GB  |
| gpt-oss:20b | 100% GPU  | 12 GB  |

`bge-m3` se carga a la vez que el modelo de chat (689 MB con contexto 4096).
