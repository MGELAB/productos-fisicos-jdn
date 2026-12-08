# Landing del Calendario Guadalupano 2027 en Beamly (MAT-85)

**Lo que se pega en Beamly:** `dist/beamly-embed.html`, completo, en un widget «Embed Code».

## Cómo se arma

`src/landing.html`, `src/landing.css` y `src/landing.js` → `python web/calendario-2027/build.py` → `dist/`.

Sigue las reglas aprendidas en la landing de diciembre (repo `MGELAB/diciembre`, ADR 0002), porque la
primera versión de esta página salió sin estilos por lo mismo:

- El editor de Beamly (GrapesJS) reescribe los `<style>` y pierde fondos y bordes → la hoja va **dentro
  del script** y se inyecta al arrancar. En `<style>` solo queda un mínimo con valores literales.
- Beamly guarda para siempre el CSS de cada versión pegada → la raíz lleva un **id nuevo en cada versión**
  (`cg` + 6 caracteres) y un escudo `all: revert` contra reglas ajenas.
- Beamly vacía los `<button>` y quita los `alt` → el texto va en `data-cg-b` y el alt en `data-cg-alt`.
- El sitio usa `<base href="/">` → ningún `href="#…"`; los saltos internos son botones.
- Sin `style=""`, `<details>`, `<table>`, `<link>` ni `<output>`.
- Ancho completo ajustado por script; fuentes de la marca (Alegreya y Montserrat) que el sitio ya carga.

## Pruebas

- `python -m pytest tests/test_landing.py`: reglas del bloque.
- `node web/calendario-2027/prueba-beamly.mjs`: pasa el bloque por GrapesJS, imita lo que además hace
  Beamly (vacía botones, quita alt) y lo pone sobre la página publicada real a 1440 y 390 px.
  Necesita `grapesjs@0.21.13` solo para esta prueba: `GJS=/ruta/a/node_modules node web/calendario-2027/prueba-beamly.mjs`.

## Publicar

1. En GitHub abre `web/calendario-2027/dist/beamly-embed.html` → botón **Raw** → Ctrl/Cmd+A → copiar.
2. En Beamly, página `calendario2027` → widget «Embed Code» → **borra todo lo que hay** → pega → guarda → publica.
3. En el editor no se ve el diseño (Beamly no corre JavaScript ahí): es normal. Revisa la página publicada.
