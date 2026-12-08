"""Arma el bloque para el widget «Embed Code» de Beamly (MAT-85).

    python web/calendario-2027/build.py

Salidas:
- dist/beamly-embed.html: lo que se pega en Beamly, completo.
- dist/vista-previa.html: el mismo bloque dentro de una página que imita a Beamly, para revisar en local.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SRC = AQUI / "src"
DIST = AQUI / "dist"
CDN = "https://cdn.shopify.com/s/files/1/0865/3209/6229/files/"

# Ilustraciones subidas a Shopify (producto «Calendario Guadalupano 2027»), en orden.
GALERIA = [
    ("Portada", "portada.jpg?v=1796687524", "Portada del Calendario Guadalupano 2027"),
    ("Enero", "arte-01.jpg?v=1796686295", "San Juan Diego y la Virgen de Guadalupe coronada, entre rosas"),
    (
        "Febrero",
        "arte-02.jpg?v=1796686295",
        "La Virgen de Guadalupe cobija a una comunidad bajo su manto: «Abrazar la vida como viene»",
    ),
    ("Marzo", "arte-03-marzo.jpg?v=1796687524", "La Virgen de Guadalupe en oración, con rayos de colores"),
    ("Abril", "arte-04.jpg?v=1796686295", "San Juan Diego abre su tilma llena de rosas ante la Virgen de Guadalupe"),
    ("Mayo", "arte-05-mayo.jpg?v=1796688504", "La Virgen de Guadalupe con una rosa, entre rosas y estrellas"),
    ("Junio", "arte-06.jpg?v=1796686295", "San Juan Diego ofrece rosas a la Virgen de Guadalupe junto a un nopal"),
    ("Julio", "arte-07.jpg?v=1796686295", "La Virgen de Guadalupe visita a Juan Bernardino enfermo"),
    ("Agosto", "arte-08.jpg?v=1796686295", "La Virgen de Guadalupe camina con familias del campo"),
    ("Septiembre", "arte-09.jpg?v=1796686295", "La Virgen de Guadalupe con manto de estrellas sobre las nubes"),
    ("Octubre", "arte-10.jpg?v=1796686295", "La Virgen de Guadalupe con el Sagrado Corazón, rosas y nopales"),
    ("Noviembre", "arte-11.jpg?v=1796686295", "Retrato de la Virgen de Guadalupe con rayos dorados"),
    ("Diciembre", "arte-12.jpg?v=1796686295", "La Virgen orando entre ángeles, al estilo de la pintura clásica"),
]

# Lo único que va en <style>: con valores literales y propiedades largas, para que el editor de
# Beamly no lo estropee. Evita el hero blanco con texto blanco mientras llega el script.
CRITICO = "#R .cg-hero{background-color:#0d4f4b;color:#ffffff}#R .cg-compra{background-color:#0d4f4b;color:#ffffff}"


def galeria_html() -> str:
    figuras = []
    for mes, archivo, alt in GALERIA:
        figuras.append(
            f'<div class="cg-mes"><img loading="lazy" src="{CDN}{archivo}&amp;width=540" width="540" height="835" '
            f'alt="{alt}" data-cg-alt="{alt}"><p class="cg-mes-nombre">{mes}</p></div>'
        )
    return "\n    ".join(figuras)


def minificar_css(css: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    # Sin tocar el espacio antes de «:»: «#R :where(...)» y «#R:where(...)» no son lo mismo.
    css = re.sub(r"\s*([{};,>])\s*", r"\1", css)
    css = re.sub(r":\s+", ":", css)
    return css.replace(";}", "}").strip()


def construir() -> dict[str, str]:
    html = (SRC / "landing.html").read_text(encoding="utf-8").replace("__GALERIA__", galeria_html())
    css = minificar_css((SRC / "landing.css").read_text(encoding="utf-8"))
    js = (SRC / "landing.js").read_text(encoding="utf-8")

    # Id propio de cada versión: el CSS que Beamly guarda de versiones anteriores no encuentra nada.
    huella = hashlib.sha1((html + css + js + CRITICO).encode()).hexdigest()[:6]
    raiz = f"cg{huella}"
    css = css.replace("#R", f"#{raiz}")
    if "</" in css:
        raise ValueError("El CSS no puede contener «</»: rompería el <script>.")
    js = js.replace("__ROOT__", raiz).replace('"__CSS__"', json.dumps(css, ensure_ascii=False))
    html = html.replace("__ROOT__", raiz)
    critico = CRITICO.replace("#R", f"#{raiz}")

    embed = (
        f"<!-- Calendario Guadalupano 2027 · bloque para Beamly «Embed Code» · versión {raiz} · MAT-85 -->\n"
        f"<style>{critico}</style>\n{html}\n<script>\n{js}</script>\n"
    )
    return {"raiz": raiz, "embed": embed}


def pagina_previa(embed: str) -> str:
    # Imita lo que molesta de Beamly: <base href="/">, letra base chica, contenedor angosto con
    # overflow:hidden y la regla de interlineado del sitio con !important.
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><base href="/">'
        "<title>Vista previa · Calendario 2027</title><style>"
        "html{font-size:13px}body{margin:0;font-family:serif;color:#333a43}"
        "body h1,body h2,body h3{line-height:1.3!important}a{color:#989606}"
        ".sitio{height:90px;background:#f5f8c8;display:flex;align-items:center;padding:0 24px;font:700 16px sans-serif}"
        ".contenido{max-width:1230px;margin:0 auto;overflow:hidden}"
        "</style></head><body><div class='sitio'>juandiegonetwork.com (encabezado de Beamly)</div>"
        f"<div class='contenido'>{embed}</div></body></html>"
    )


def main() -> None:
    r = construir()
    DIST.mkdir(exist_ok=True)
    (DIST / "beamly-embed.html").write_text(r["embed"], encoding="utf-8")
    (DIST / "vista-previa.html").write_text(pagina_previa(r["embed"]), encoding="utf-8")
    kb = len(r["embed"].encode()) / 1024
    print(f"✔ dist/beamly-embed.html ({kb:.1f} KB, raíz #{r['raiz']})")


if __name__ == "__main__":
    main()
