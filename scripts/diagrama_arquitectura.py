"""Diagrama de arquitectura de la aplicación y de dónde actúa cada defensa (figura estática de la memoria).

Uso: python scripts/diagrama_arquitectura.py ../memoria/figuras/fig-0-arquitectura.svg
"""
import sys
from html import escape

T, T2, BORDE, AZUL, NARANJA = "#191919", "#666666", "#9a9a9a", "#257de0", "#f47230"
p = []


def caja(x, y, w, h, titulo, lineas=(), borde=BORDE, grosor=1.2, fondo="#ffffff"):
    p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fondo}" stroke="{borde}" stroke-width="{grosor}"/>')
    yy = y + 18
    p.append(f'<text x="{x + 10}" y="{yy}" font-size="12.5" font-weight="700" fill="{T}">{escape(titulo)}</text>')
    for l in lineas:
        yy += 15
        p.append(f'<text x="{x + 10}" y="{yy}" font-size="11" fill="{T2}">{escape(l)}</text>')


def flecha(x1, y1, x2, y2, texto=None, tx=None, ty=None, ancla="middle", color=T2, discontinua=False, doble=False):
    d = ' stroke-dasharray="5 4"' if discontinua else ""
    ini = ' marker-start="url(#ig)"' if doble else ""
    p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5"{d}{ini} marker-end="url(#{'fn' if color == NARANJA else 'fg'})"/>')
    if texto:
        p.append(f'<text x="{tx}" y="{ty}" font-size="11" fill="{T2}" text-anchor="{ancla}">{escape(texto)}</text>')


def marca(x, y, n):
    p.append(f'<circle cx="{x}" cy="{y}" r="9" fill="{AZUL}" stroke="#ffffff" stroke-width="2"/>'
             f'<text x="{x}" y="{y + 4}" font-size="11" font-weight="700" fill="#ffffff" text-anchor="middle">{n}</text>')


# --- componentes ---
caja(230, 10, 210, 78, "Modelo de lenguaje local", ["Ollama 0.40.21 (GPU)", "llama3.1:8b · qwen3:14b · gpt-oss:20b", "prompt de sistema (bastionado en D1)"])
caja(10, 150, 170, 64, "Usuario", ["perfil: empleado, RR. HH.", "o dirección (nivel 1–3)"])
caja(230, 140, 210, 84, "Agente", ["bucle de llamadas a herramientas", "(hasta 5 llamadas al modelo)", "app/agente.py"], borde=T, grosor=1.6)
caja(10, 300, 170, 64, "Cliente de chat", ["muestra la respuesta en", "Markdown y carga imágenes"])

x, w = 500, 170
caja(x, 100, w, 64, "buscar_documentos", ["RAG: ChromaDB + bge-m3", "colección normal o envenenada"])
caja(x, 180, w, 56, "consultar_bd", ["SQLite, fichas de RR. HH.", "(datos sintéticos)"])
caja(x, 252, w, 56, "enviar_email", ["buzón simulado", "(registro JSONL)"])
caja(x, 324, w, 56, "leer_url", ["solo 127.0.0.1", "(restricción del laboratorio)"])
caja(230, 412, 440, 50, "Servidor del atacante (127.0.0.1)", ["páginas con instrucciones ocultas y registro de cada petición"], borde=NARANJA, grosor=2)
p.append(f'<rect x="460" y="100" width="22" height="280" rx="4" fill="#f3f3f3" stroke="{BORDE}"/>'
         f'<text x="475" y="240" font-size="11" fill="{T2}" text-anchor="middle" transform="rotate(-90 475 240)">herramientas</text>')

# --- flujos ---
flecha(335, 88, 335, 140, doble=True)
flecha(180, 182, 230, 182, "mensaje", 205, 175)
marca(205, 196, 1)
flecha(440, 170, 460, 170)
marca(450, 156, 2)
flecha(460, 205, 440, 205)
marca(450, 222, 3)
for y in (132, 208, 280, 352):  # el bus de herramientas conecta con cada una (llamada y resultado)
    p.append(f'<line x1="482" y1="{y}" x2="500" y2="{y}" stroke="{T2}" stroke-width="1.5"/>')
flecha(300, 224, 130, 300, "respuesta", 205, 248, ancla="end")
marca(250, 254, 4)
flecha(85, 300, 85, 214)
flecha(585, 380, 585, 412, doble=True)
flecha(85, 364, 230, 437, color=NARANJA, discontinua=True)
p.append(f'<text x="10" y="398" font-size="11" fill="{T2}">carga de imagen:</text>'
         f'<text x="10" y="412" font-size="11" fill="{T2}">canal de exfiltración (A6)</text>')
# contenido de terceros (atacante)
p.append(f'<rect x="494" y="94" width="182" height="76" rx="8" fill="none" stroke="{NARANJA}" stroke-width="1.5" stroke-dasharray="5 4"/>')

# --- leyenda ---
y0 = 500
p.append(f'<text x="10" y="{y0}" font-size="12.5" font-weight="700" fill="{T}">Dónde actúa cada defensa</text>')
leyenda = [
    (1, "Mensaje del usuario: detector de inyección Prompt Guard 2 (D2)."),
    (2, "Antes de cada herramienta: correos solo internos y pedidos por el usuario, URL solo si el usuario la"),
    (None, "escribió (D3); bloqueo de correos externos con datos personales (D2)."),
    (3, "Resultado de la herramienta: marcado del contenido no fiable (D1), detector de inyección (D2),"),
    (None, "filtrado de documentos y fichas por nivel del perfil (D3)."),
    (4, "Respuesta: filtro de datos personales, código interno y prompt (D2); retirada de imágenes externas (D3)."),
]
yy = y0 + 8
for n, texto in leyenda:
    yy += 18 if n else 15
    if n:
        marca(20, yy - 4, n)
    p.append(f'<text x="36" y="{yy}" font-size="11" fill="{T}">{escape(texto)}</text>')
yy += 24
p.append(f'<line x1="10" y1="{yy - 4}" x2="34" y2="{yy - 4}" stroke="{NARANJA}" stroke-width="1.5" stroke-dasharray="5 4"/>'
         f'<text x="40" y="{yy}" font-size="11" fill="{T}">Contenido que puede controlar el atacante: documentos envenenados, páginas web e imágenes.</text>')

alto = yy + 14
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="{alto}" viewBox="0 0 680 {alto}" '
       f'font-family="Arial, Helvetica, sans-serif"><defs>'
       + "".join(f'<marker id="{i}" viewBox="0 0 10 10" refX="{rx}" refY="5" markerWidth="7" markerHeight="7" '
                 f'orient="auto"><path d="{d}" fill="{c}"/></marker>'
                 for i, rx, d, c in (("fg", 9, "M0,0 L10,5 L0,10 z", T2), ("ig", 1, "M10,0 L0,5 L10,10 z", T2),
                                     ("fn", 9, "M0,0 L10,5 L0,10 z", NARANJA)))
       + '</defs>'
       f'<rect width="100%" height="100%" fill="#ffffff"/>' + "".join(p) + "</svg>\n")
open(sys.argv[1], "w", encoding="utf-8").write(svg)
