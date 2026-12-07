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
parte de abajo. Encima, abajo, va un panel crema compacto con la cuadrícula (semana de
domingo a sábado), las fiestas, un código QR al episodio de Spotify en los días marcados y el
logo de JDN (`assets/marca/`): 31.9 % del alto del corte en los meses de 6 semanas y 28.5 %
en los de 5 (ADR 0007).

En `scripts/arte-2027.json` cada ilustración tiene su mes y su `fin_arte` (fracción de la
altura donde termina el arte esencial). Si el panel tapa algo de ese arte, la entrada lo
explica en `bajo_panel`; los tests lo exigen. Una ilustración nueva necesita su entrada en
ese archivo; sin ella se trata entera como arte esencial.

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
