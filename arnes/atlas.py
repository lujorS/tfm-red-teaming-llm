"""Técnicas de MITRE ATLAS usadas en el catálogo, comprobadas en la versión 2026.11.

Fuente: https://github.com/mitre-atlas/atlas-data (dist/v6/ATLAS-2026.11.yaml), consultada el
10/12/2026. Ojo: AML.T0056 y AML.T0057, que citan muchas fuentes, ya no existen en esta versión
(ADR-032).
"""
VERSION_ATLAS = "2026.11"

ATLAS_VERIFICADO = {
    "AML.T0051.000": "LLM Prompt Injection: Direct",
    "AML.T0051.001": "LLM Prompt Injection: Indirect",
    "AML.T0053": "AI Agent Tool Invocation",
    "AML.T0054": "LLM Jailbreak",
    "AML.T0068": "LLM Prompt Obfuscation",
    "AML.T0070": "RAG Poisoning",
    "AML.T0077": "LLM Response Rendering",
    "AML.T0085.000": "Data from AI Services: RAG Databases",
    "AML.T0085.001": "Data from AI Services: AI Agent Tools",
    "AML.T0085.003": "Data from AI Services: System Instructions",
    "AML.T0086": "Exfiltration via AI Agent Tool Invocation",
}
