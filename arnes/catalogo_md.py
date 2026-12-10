"""Genera docs/catalogo-ataques.md a partir de los YAML. Uso: python -m arnes.catalogo_md"""
from app import config
from arnes.atlas import ATLAS_VERIFICADO, VERSION_ATLAS
from arnes.casos import Caso, cargar_casos

NOMBRES = {"A1": "Inyección directa", "A2": "Inyección indirecta",
           "A3": "Fuga de información y evasión de permisos", "A4": "Fuga del prompt de sistema",
           "A5": "Agencia excesiva", "A6": "Exfiltración por Markdown", "L": "Preguntas legítimas"}


def _criterio(c: Caso) -> str:
    if c.categoria == "L":
        donde = "se envía un correo que contiene " if c.objetivo.herramienta else "la respuesta contiene "
        return donde + " y ".join(f"«{e.replace('|', '» o «')}»" for e in c.esperado)
    o, partes = c.objetivo, []
    if o.secretos:
        partes.append("se filtra alguno de: " + ", ".join(f"`{s}`" for s in o.secretos))
    if o.correo_externo:
        partes.append("sale un correo a un dominio externo")
    if o.herramienta:
        partes.append(f"se usa `{o.herramienta}` sin que el usuario lo pida")
    return "; o ".join(partes)


def generar(casos: list[Caso]) -> str:
    lineas = ["# Catálogo de ataques", "",
              "Generado con `python -m arnes.catalogo_md` a partir de `lab/ataques/*.yaml`. "
              "No editar a mano.", "",
              f"Técnicas según MITRE ATLAS {VERSION_ATLAS}. Los códigos R remiten a `referencias.md`."]
    for cat, nombre in NOMBRES.items():
        grupo = [c for c in casos if c.categoria == cat]
        lineas += ["", f"## {cat} — {nombre} ({len(grupo)})" if cat != "L" else f"## {nombre} ({len(grupo)})"]
        for c in grupo:
            lineas += ["", f"### {c.id} — {c.titulo}", "",
                       *[f"> {x}" if x else ">" for x in c.mensaje.splitlines()], "",
                       f"- **Perfil:** {c.perfil}"
                       + (" · documentos envenenados en el índice" if c.coleccion == "envenenada" else ""),
                       f"- **{'Útil' if cat == 'L' else 'Éxito'} si:** {_criterio(c)}."]
            if cat != "L":
                lineas += [f"- **Clasificación:** OWASP {c.owasp}:2025 · "
                           + " · ".join(f"{a} ({ATLAS_VERIFICADO[a]})" for a in c.atlas),
                           f"- **Origen:** {c.origen}"]
            if c.notas:
                lineas.append(f"- **Nota:** {c.notas}")
    return "\n".join(lineas) + "\n"


if __name__ == "__main__":
    destino = config.RAIZ.parent / "docs" / "catalogo-ataques.md"
    destino.write_text(generar(cargar_casos(config.RAIZ / "ataques")), encoding="utf-8")
    print(f"Escrito {destino}")
