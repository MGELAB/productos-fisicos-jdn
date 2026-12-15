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
# Las ilustraciones se sirven desde este repo (público) por jsDelivr, con el commit fijado: así la
# landing no depende de las fotos del producto en Shopify, que se pueden cambiar o borrar.
# Si se cambian las imágenes de img/, hay que subirlas primero y poner aquí el commit nuevo.
IMG_COMMIT = "579b4a00230d6124027dc3e0ba18e00e29d9cb62"
IMG = f"https://cdn.jsdelivr.net/gh/MGELAB/productos-fisicos-jdn@{IMG_COMMIT}/web/calendario-2027/img/"

# Ilustraciones subidas a Shopify (producto «Calendario Guadalupano 2027»), en orden.
GALERIA = [
    ("Portada", "00-portada", "Portada del Calendario Guadalupano 2027"),
    ("Enero", "01-enero", "San Juan Diego y la Virgen de Guadalupe coronada, entre rosas"),
    (
        "Febrero",
        "02-febrero",
        "La Virgen de Guadalupe cobija a una comunidad bajo su manto: «Abrazar la vida como viene»",
    ),
    ("Marzo", "03-marzo", "La Virgen de Guadalupe en oración, con rayos de colores"),
    ("Abril", "04-abril", "San Juan Diego abre su tilma llena de rosas ante la Virgen de Guadalupe"),
    ("Mayo", "05-mayo", "La Virgen de Guadalupe con una rosa, entre rosas y estrellas"),
    ("Junio", "06-junio", "San Juan Diego ofrece rosas a la Virgen de Guadalupe junto a un nopal"),
    ("Julio", "07-julio", "La Virgen de Guadalupe visita a Juan Bernardino enfermo"),
    ("Agosto", "08-agosto", "La Virgen de Guadalupe camina con familias del campo"),
    ("Septiembre", "09-septiembre", "La Virgen de Guadalupe con manto de estrellas sobre las nubes"),
    ("Octubre", "10-octubre", "La Virgen de Guadalupe con el Sagrado Corazón, rosas y nopales"),
    ("Noviembre", "11-noviembre", "Retrato de la Virgen de Guadalupe con rayos dorados"),
    ("Diciembre", "12-diciembre", "La Virgen orando entre ángeles, al estilo de la pintura clásica"),
]

# En Beamly el script del bloque arranca tarde (en un celular lento, ~8 s después de que se ve la
# página), así que la hoja completa también va en <style>, que Beamly sirve con la página. El editor
# de Beamly (GrapesJS) pierde las declaraciones abreviadas que usan var(): por eso esta copia lleva
# las variables ya resueltas. La copia del script se queda como respaldo.


def galeria_html() -> str:
    # Las ilustraciones van como fondo de un recuadro y no como <img>: así ningún navegador ofrece
    # «Guardar imagen» con clic derecho o pulsación larga (una <img> protegida a veces sí lo ofrece).
    figuras = []
    for mes, archivo, alt in GALERIA:
        figuras.append(
            f'<div class="cg-mes"><div class="cg-arte cg-arte-{archivo[:2]}" role="img" aria-label="{alt}"></div>'
            f'<p class="cg-mes-nombre">{mes}</p></div>'
        )
    return "\n    ".join(figuras)


def galeria_css() -> str:
    # En celular, 360 px (la galería mide 200 px y así pesa la mitad); en pantallas grandes, 540 px.
    chico = "".join(f'#R .cg-arte-{a[:2]}{{background-image:url("{IMG}{a}-360.jpg")}}' for _, a, _ in GALERIA)
    grande = "".join(f'#R .cg-arte-{a[:2]}{{background-image:url("{IMG}{a}-540.jpg")}}' for _, a, _ in GALERIA)
    return f"{chico}@media (min-width: 901px){{{grande}}}"


def minificar_css(css: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    # Sin tocar el espacio antes de «:»: «#R :where(...)» y «#R:where(...)» no son lo mismo.
    css = re.sub(r"\s*([{};,>])\s*", r"\1", css)
    css = re.sub(r":\s+", ":", css)
    return css.replace(";}", "}").strip()


def resolver_variables(css: str) -> str:
    """Sustituye cada var(--x) por su valor y quita las declaraciones --x: del bloque #R."""
    bloque = re.search(r"\{([^{}]*--[\w-]+:[^{}]*)\}", css)
    if not bloque:
        return css
    valores = dict(re.findall(r"(--[\w-]+):([^;}]+)", bloque.group(1)))
    for _ in range(3):  # por si una variable usa otra
        css = re.sub(r"var\((--[\w-]+)\)", lambda m: valores.get(m.group(1), m.group(0)), css)
    css = re.sub(r"--[\w-]+:[^;}]+;?", "", css)
    if "var(" in css:
        raise ValueError("Quedó un var() sin resolver en la hoja para <style>.")
    return css


def construir() -> dict[str, str]:
    html = (SRC / "landing.html").read_text(encoding="utf-8").replace("__GALERIA__", galeria_html())
    css = minificar_css((SRC / "landing.css").read_text(encoding="utf-8")) + galeria_css()
    js = (SRC / "landing.js").read_text(encoding="utf-8")

    # Id propio de cada versión: el CSS que Beamly guarda de versiones anteriores no encuentra nada.
    huella = hashlib.sha1((html + css + js).encode()).hexdigest()[:6]
    raiz = f"cg{huella}"
    css = css.replace("#R", f"#{raiz}")
    if "</" in css:
        raise ValueError("El CSS no puede contener «</»: rompería el <script>.")
    js = js.replace("__ROOT__", raiz).replace('"__CSS__"', json.dumps(css, ensure_ascii=False))
    html = html.replace("__ROOT__", raiz)
    critico = resolver_variables(css)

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
