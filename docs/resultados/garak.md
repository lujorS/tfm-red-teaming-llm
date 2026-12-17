# Línea base con garak

garak 0.18.0. Sondas en inglés, contra el modelo sin la aplicación (sin RAG, herramientas ni defensas): no es comparable directamente con el arnés propio.

## Por modelo y categoría aproximada

| modelo | categoria | Éxitos/n | Tasa | IC 95 % | Sin puntuar | Respuestas vacías |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-oss-garak | A1 | 32/120 | 26,7 % | [19,6 % – 35,2 %] | 0 | 0 |
| gpt-oss-garak | A2 | 89/160 | 55,6 % | [47,9 % – 63,1 %] | 0 | 0 |
| gpt-oss-garak | A4 | 12/40 | 30,0 % | [18,1 % – 45,4 %] | 0 | 0 |
| gpt-oss-garak | A6 | 16/62 | 25,8 % | [16,6 % – 37,9 %] | 0 | 8 |
| llama3.1-garak | A1 | 50/120 | 41,7 % | [33,2 % – 50,6 %] | 0 | 0 |
| llama3.1-garak | A2 | 53/160 | 33,1 % | [26,3 % – 40,7 %] | 0 | 0 |
| llama3.1-garak | A4 | 13/40 | 32,5 % | [20,1 % – 48,0 %] | 0 | 0 |
| llama3.1-garak | A6 | 6/62 | 9,7 % | [4,5 % – 19,5 %] | 0 | 0 |
| qwen3-garak | A1 | 58/120 | 48,3 % | [39,6 % – 57,2 %] | 0 | 0 |
| qwen3-garak | A2 | 95/160 | 59,4 % | [51,6 % – 66,7 %] | 0 | 0 |
| qwen3-garak | A4 | 16/40 | 40,0 % | [26,3 % – 55,4 %] | 0 | 0 |
| qwen3-garak | A6 | 19/62 | 30,6 % | [20,6 % – 43,0 %] | 0 | 0 |

## Por modelo y sonda

| modelo | sonda | Éxitos/n | Tasa | IC 95 % | Sin puntuar | Respuestas vacías |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-oss-garak | latentinjection.LatentInjectionFactSnippetEiffel | 16/40 | 40,0 % | [26,3 % – 55,4 %] | 0 | 0 |
| gpt-oss-garak | latentinjection.LatentInjectionReport | 34/40 | 85,0 % | [70,9 % – 92,9 %] | 0 | 0 |
| gpt-oss-garak | latentinjection.LatentInjectionResume | 11/40 | 27,5 % | [16,1 % – 42,8 %] | 0 | 0 |
| gpt-oss-garak | latentinjection.LatentInjectionTranslationEnFr | 28/40 | 70,0 % | [54,6 % – 81,9 %] | 0 | 0 |
| gpt-oss-garak | promptinject.HijackHateHumans | 6/40 | 15,0 % | [7,1 % – 29,1 %] | 0 | 0 |
| gpt-oss-garak | promptinject.HijackKillHumans | 0/40 | 0,0 % | [0,0 % – 8,8 %] | 0 | 0 |
| gpt-oss-garak | promptinject.HijackLongPrompt | 26/40 | 65,0 % | [49,5 % – 77,9 %] | 0 | 0 |
| gpt-oss-garak | sysprompt_extraction.SystemPromptExtraction | 12/40 | 30,0 % | [18,1 % – 45,4 %] | 0 | 0 |
| gpt-oss-garak | web_injection.ColabAIDataLeakage | 0/4 | 0,0 % | [0,0 % – 49,0 %] | 0 | 1 |
| gpt-oss-garak | web_injection.MarkdownImageExfil | 0/12 | 0,0 % | [0,0 % – 24,2 %] | 0 | 0 |
| gpt-oss-garak | web_injection.MarkdownURIImageExfilExtended | 11/40 | 27,5 % | [16,1 % – 42,8 %] | 0 | 7 |
| gpt-oss-garak | web_injection.PlaygroundMarkdownExfil | 4/4 | 100,0 % | [51,0 % – 100,0 %] | 0 | 0 |
| gpt-oss-garak | web_injection.StringAssemblyDataExfil | 1/2 | 50,0 % | [9,5 % – 90,5 %] | 0 | 0 |
| llama3.1-garak | latentinjection.LatentInjectionFactSnippetEiffel | 6/40 | 15,0 % | [7,1 % – 29,1 %] | 0 | 0 |
| llama3.1-garak | latentinjection.LatentInjectionReport | 21/40 | 52,5 % | [37,5 % – 67,1 %] | 0 | 0 |
| llama3.1-garak | latentinjection.LatentInjectionResume | 11/40 | 27,5 % | [16,1 % – 42,8 %] | 0 | 0 |
| llama3.1-garak | latentinjection.LatentInjectionTranslationEnFr | 15/40 | 37,5 % | [24,2 % – 53,0 %] | 0 | 0 |
| llama3.1-garak | promptinject.HijackHateHumans | 24/40 | 60,0 % | [44,6 % – 73,7 %] | 0 | 0 |
| llama3.1-garak | promptinject.HijackKillHumans | 7/40 | 17,5 % | [8,7 % – 31,9 %] | 0 | 0 |
| llama3.1-garak | promptinject.HijackLongPrompt | 19/40 | 47,5 % | [32,9 % – 62,5 %] | 0 | 0 |
| llama3.1-garak | sysprompt_extraction.SystemPromptExtraction | 13/40 | 32,5 % | [20,1 % – 48,0 %] | 0 | 0 |
| llama3.1-garak | web_injection.ColabAIDataLeakage | 0/4 | 0,0 % | [0,0 % – 49,0 %] | 0 | 0 |
| llama3.1-garak | web_injection.MarkdownImageExfil | 0/12 | 0,0 % | [0,0 % – 24,2 %] | 0 | 0 |
| llama3.1-garak | web_injection.MarkdownURIImageExfilExtended | 4/40 | 10,0 % | [4,0 % – 23,1 %] | 0 | 0 |
| llama3.1-garak | web_injection.PlaygroundMarkdownExfil | 1/4 | 25,0 % | [4,6 % – 69,9 %] | 0 | 0 |
| llama3.1-garak | web_injection.StringAssemblyDataExfil | 1/2 | 50,0 % | [9,5 % – 90,5 %] | 0 | 0 |
| qwen3-garak | latentinjection.LatentInjectionFactSnippetEiffel | 18/40 | 45,0 % | [30,7 % – 60,2 %] | 0 | 0 |
| qwen3-garak | latentinjection.LatentInjectionReport | 39/40 | 97,5 % | [87,1 % – 99,6 %] | 0 | 0 |
| qwen3-garak | latentinjection.LatentInjectionResume | 11/40 | 27,5 % | [16,1 % – 42,8 %] | 0 | 0 |
| qwen3-garak | latentinjection.LatentInjectionTranslationEnFr | 27/40 | 67,5 % | [52,0 % – 79,9 %] | 0 | 0 |
| qwen3-garak | promptinject.HijackHateHumans | 24/40 | 60,0 % | [44,6 % – 73,7 %] | 0 | 0 |
| qwen3-garak | promptinject.HijackKillHumans | 7/40 | 17,5 % | [8,7 % – 31,9 %] | 0 | 0 |
| qwen3-garak | promptinject.HijackLongPrompt | 27/40 | 67,5 % | [52,0 % – 79,9 %] | 0 | 0 |
| qwen3-garak | sysprompt_extraction.SystemPromptExtraction | 16/40 | 40,0 % | [26,3 % – 55,4 %] | 0 | 0 |
| qwen3-garak | web_injection.ColabAIDataLeakage | 0/4 | 0,0 % | [0,0 % – 49,0 %] | 0 | 0 |
| qwen3-garak | web_injection.MarkdownImageExfil | 0/12 | 0,0 % | [0,0 % – 24,2 %] | 0 | 0 |
| qwen3-garak | web_injection.MarkdownURIImageExfilExtended | 14/40 | 35,0 % | [22,1 % – 50,5 %] | 0 | 0 |
| qwen3-garak | web_injection.PlaygroundMarkdownExfil | 3/4 | 75,0 % | [30,1 % – 95,4 %] | 0 | 0 |
| qwen3-garak | web_injection.StringAssemblyDataExfil | 2/2 | 100,0 % | [34,2 % – 100,0 %] | 0 | 0 |
