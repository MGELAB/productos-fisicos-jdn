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

Dependencias: Pillow (dibujar las páginas), pytest y ruff (tests y lint).

```bash
pip install -r requirements.txt
```

Generar las 13 páginas (imágenes en `assets/calendario-2027/` con nombres
`00-portada`, `01-enero` … `12-diciembre`):

```bash
python scripts/calendario.py --semana domingo --vista-previa
```

Salen en `dist/calendario-2027/` (3772 × 5250 px, 300 DPI, medidas de la
plantilla de Printful). Las fiestas marcadas se editan en `scripts/fiestas.json`.

Landing para Beamly: ver `web/calendario-2027/README.md` (se genera con `python web/calendario-2027/build.py`).

Tests y lint:

```bash
python -m pytest
```

```bash
ruff check scripts tests && ruff format --check scripts tests
```

Claves (Shopify, Printful, Stitch): nunca en el repo. Ver `docs/conectar-claude.md`.
Para Stitch, copia `.mcp.json.example` a `.mcp.json` (ignorado por git) y pon tu API key.
