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

Generar las 13 páginas (imágenes en `assets/calendario-2027/` con nombres
`00-portada`, `01-enero` … `12-diciembre`):

```bash
python scripts/calendario.py --semana domingo --vista-previa
```

Salen en `dist/calendario-2027/` (3772 × 5250 px, 300 DPI, medidas de la
plantilla de Printful). Cada ilustración cubre la página entera y la cuadrícula
(semana de domingo a sábado) va encima de la mitad inferior, con las fiestas y un
código QR al episodio de Spotify en los días marcados.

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

Si `opencv-python-headless` está instalado, un test además decodifica un QR
(si no, se salta; no es dependencia del proyecto).

```bash
ruff check scripts tests && ruff format --check scripts tests
```

Claves (Shopify, Printful, Stitch): nunca en el repo. Ver `docs/conectar-claude.md`.
Para Stitch, copia `.mcp.json.example` a `.mcp.json` (ignorado por git) y pon tu API key.
