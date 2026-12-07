# productos-fisicos-jdn

Productos físicos de Juan Diego Network. Primer producto: calendario de pared
2027 impreso bajo demanda en Printful, vendido con una tienda Shopify nueva y
mostrado en juandiegonetwork.com (Beamly) con el Buy Button de Shopify.
Fase 2: enlaces de afiliado.

Proyecto en Linear: `productos-fisicos-jdn` (equipo MAT).

## Empieza aquí

- [`docs/guia-paso-a-paso.md`](docs/guia-paso-a-paso.md): todos los pasos, en orden, con costos.
- [`docs/conectar-claude.md`](docs/conectar-claude.md): cómo dar acceso a Claude a Shopify y Printful.
- [`docs/decisions/`](docs/decisions/): decisiones de arquitectura (ADRs).

## Setup

Documentación de la tienda en `docs/tienda/` y un script que genera las páginas
del calendario con la cuadrícula en español (`scripts/calendario.py`), para el
producto «Wall Calendar (blank)» de Printful.

Dependencias: Pillow (dibujar las páginas), segno (códigos QR), pytest y ruff
(tests y lint). Fuentes: Montserrat y Lato, las de la portada
(`sudo apt-get install fonts-montserrat fonts-lato`); si faltan, el script usa DejaVu.

```bash
pip install -r requirements.txt
```

Generar las 13 páginas (imágenes en `assets/calendario-2027/`, no versionadas: los
archivos de `scripts/arte-2027.json` (portada y meses), o nombres `00-portada`,
`01-enero` … `12-diciembre`):

```bash
python scripts/calendario.py --semana domingo --vista-previa
```

Salen en `dist/calendario-2027/` (3772 × 5250 px, 300 DPI, medidas de la
plantilla de Printful). Cada ilustración ocupa la página completa: se escala de forma
uniforme (≈1.0016 para las de 3300 × 5100) para cubrir exactamente la línea de corte, sin
reducirla ni recortarla ni tocar sus píxeles, y el sangrado que quita la guillotina se rellena
en espejo de sus bordes (`scripts/composicion.py`, solo Pillow). Las dos casi cuadradas
(octubre y diciembre) van a todo el ancho del corte, pegadas arriba, y el panel ocupa la
parte de abajo. Encima, abajo, va un panel crema con la cuadrícula (semana de
domingo a sábado), las fiestas y un código QR al episodio de Spotify en los días marcados; sin
logo, y el pie «Escanea el código QR…» en la misma línea que el título; el encabezado (título,
pie y DOM–SÁB) es idéntico en los 12 meses. Filas de 191 px (lo que pide el QR de 185 px), así
que el panel ocupa el 20–30 % del alto del corte (ADR 0008). La última fila acaba a 0.5″ (150 px)
de la línea de corte inferior en los 12 meses; el panel termina 30 px más abajo (el mismo
acolchado que a los lados, esquinas redondeadas) y por debajo, hasta el corte y el sangrado, se
ve la ilustración: su borde inferior real (también en febrero, que va subida) o, en las casi
cuadradas, la franja inferior de la propia ilustración repetida (`franja_bajo_panel` en
`scripts/composicion.py`).

El panel no debe tapar el arte. En `scripts/arte-2027.json` cada ilustración tiene su mes,
`inicio_arte` y `fin_arte` (fracciones de la altura donde empieza y termina su arte esencial).
Para cada mes el script elige la disposición menos intrusiva con la que el panel queda por debajo
de `fin_arte`: tal cual; subiendo la ilustración lo justo (misma escala; arriba solo se pierde
fondo, hasta dejar `inicio_arte` a ≈ 1.2 % del corte, o lo que diga su `respiro`); la última
semana en celdas partidas «23/30», tal cual y luego subiendo. `holgura` fija el aire mínimo
sobre el panel si no valen los 8 px generales (febrero: 20, para la pancarta). Si el artista
pintó un velo para la cuadrícula (`velo`, hoy mayo), el panel lo tapa entero, de lado a lado y
con esquinas rectas (por debajo, como en los demás meses, se ve la ilustración). La salida dice
qué eligió en cada mes. Si ni así se puede (julio y
noviembre, cuyo arte llega hasta abajo, y septiembre, que tapa la punta de un rayo), lo avisa con ⚠ y
`bajo_panel` explica qué queda tapado; los tests lo exigen. Una ilustración nueva necesita su
entrada en ese archivo; sin ella se trata entera como arte esencial. Si la firma del artista queda
bajo el panel, `firma` (caja `origen`, `destino` y `escala`, en px del original; `color`
opcional) copia solo su trazo a una zona visible del fondo; hoy solo la usa septiembre, en
crema, con `borrar_origen` (borra la firma de su sitio rellenando solo su trazo con el fondo vecino). Los PNG que pasen de 29 MB se vuelven a guardar con la máxima compresión sin pérdida; si aun así pasan, la salida lo avisa
(hoy septiembre, ≈ 31 MB).

La portada es arte final del cliente (logo, título y créditos ya puestos): la entrada
`portada` de `scripts/arte-2027.json` da su archivo (`portada.png`) y cuántos px se
quitan arriba (`recorte_superior`); el script solo recorta a 3772 × 5250, sin escalar
ni dibujar nada encima. Si ese archivo no está en la carpeta de imágenes, se usa
`00-portada.*` dentro de la zona segura sobre blanco (respaldo).

Las fiestas, etiquetas y enlaces están en `scripts/fiestas-2027.json`, sacado de
`docs/calendario/fiestas-liturgicas-2027.md` y `docs/calendario/enlaces-spotify-2027.tsv`;
`tests/test_fiestas.py` comprueba que coinciden.

Un solo mes, con una ilustración concreta:

```bash
python scripts/calendario.py --mes 12 --imagen-mes ruta/ilustracion.png --salida dist
```

Tests y lint:

```bash
python -m pytest
```

Si `opencv-python-headless` está instalado, dos tests además decodifican los QR (uno, los
61 QR impresos en las 12 páginas); si no, se saltan (no es dependencia del proyecto).

```bash
ruff check scripts tests && ruff format --check scripts tests
```

Claves (Shopify, Printful, Stitch): nunca en el repo. Ver `docs/conectar-claude.md`.
Para Stitch, copia `.mcp.json.example` a `.mcp.json` (ignorado por git) y pon tu API key.
