# 0006 · Composición de las páginas: panel de cuadrícula que no tapa el arte

Fecha: 2026-12-07 · Estado: **reemplazada en parte por [0007](0007-arte-a-pagina-completa-y-cuadricula-compacta.md)** (colocación del arte y medidas del panel; siguen vigentes el panel opaco, los domingos con santo, los audífonos y la portada) · Issue: MAT-89

## Contexto

- Producto 804 (ADR 0004): cada mes es una página de 3772 × 5250 px a 300 DPI que lleva la
  ilustración y la cuadrícula. Corte del 11″ × 17″: x 234–3539, y 74–5177; zona segura:
  x 289–3483, y 281–5090.
- Las 12 ilustraciones son de varios tamaños (3300 × 5100 la mayoría; dos casi cuadradas y una
  de 2116 × 3325) y varias se pensaron para el 1643, con un fondo que se desvanece abajo.
- La primera muestra (commit `cb5c1ec`) ponía la ilustración a página completa y la cuadrícula
  encima, en un panel crema semitransparente. Mateo pidió (7 dic) que **la cuadrícula no tape el
  arte**: debe ir sobre el fondo de cada ilustración y, donde no alcance, extender el fondo.
  También pidió audífonos en lugar de la flecha junto a «Escucha» y que los santos que caen en
  domingo muestren el domingo litúrgico sin perder el QR.
- Regla del proyecto: cero costo sin aprobación.

## Opciones consideradas

1. **Arte a página completa con panel semitransparente encima** (la primera muestra).
   Descartado: tapa la mitad de abajo del arte y el texto pequeño pierde contraste.
2. **Extender el fondo con generación de imagen por IA** (outpainting). Descartado: servicio de
   pago y redibuja píxeles del artista.
3. **Panel opaco abajo, arte arriba sin cruzarlo y fondo extendido localmente con Pillow.**

## Decisión

Opción 3, implementada en `scripts/composicion.py` y `scripts/calendario.py`:

- **Panel de cuadrícula opaco** (crema, opacidad 255, esquinas de 56 px) en x 269–3503,
  y 2920–5110: 2190 px, el 41.7 % del alto. Opaco porque el texto pequeño necesita fondo limpio y
  no se debe intuir arte detrás.
- **El panel no tapa el arte esencial.** Cada ilustración tiene en `scripts/arte-2027.json` su mes
  y su `fin_arte` (fracción de su altura donde termina el arte esencial; lo de debajo es fondo).
  La ilustración se pega arriba, en el corte, centrada y a todo el ancho del corte si su arte
  esencial no baja de y 2890 (30 px de holgura sobre el panel); si bajaría, se reduce lo justo.
  No se redibuja ni se altera ningún píxel de la ilustración.
- **Fondo extendido localmente con Pillow**, sin generación de imagen de pago: lo que la
  ilustración no cubre (sangrado, laterales, parte de abajo) se rellena con reflejos de sus
  bordes (abajo, solo del fondo bajo `fin_arte`), desenfoque progresivo y un degradado de sus
  colores; por ilustración se elige `reflejo`, `degradado` o `color` liso, y si los laterales se
  estiran o se reflejan. Hay ajustes de recorte para originales con sangrado propio.
- **Cuadrícula:** título del mes y año, semana de domingo a sábado, 6 filas de 285 px (0.95″);
  solemnidades con fondo dorado claro y filete dorado; domingos con fondo verde agua y número
  turquesa. El tamaño de las etiquetas es el mismo en las 12 páginas (el mayor que cabe en el
  mes más apretado; mínimo 29 px ≈ 7 pt).
- **QR** arriba a la derecha de la celda (ADR 0005) y, debajo, un **ícono de audífonos** dibujado
  con Pillow (a 4× y reducido, para bordes suaves) junto a «Escucha», en turquesa.
- **Domingos con santo** (2 may, 25 jul, 5 sep, 17 oct): la celda lleva el nombre litúrgico del
  domingo (rango T) y **conserva el QR** al episodio del santo.
- **Logo de JDN** a color (`assets/marca/jdn-logo-color.png`), 330 px (1.1″) de ancho, centrado
  **bajo la cuadrícula**, tras el pie «Escanea el código QR… · juandiegonetwork.com», dentro de la
  zona segura.
- **Portada:** es arte final del cliente y no se compone; solo se recorta a 3772 × 5250 sin
  escalar (entrada `portada` de `scripts/arte-2027.json`).

## Consecuencias

- Sin costo y reproducible: todo es Pillow y se regenera con `python scripts/calendario.py`.
- El arte esencial siempre queda a la vista; a cambio, las ilustraciones cuyo arte llega muy
  abajo se reducen (65–87 % del ancho del corte) y el fondo extendido se nota en los laterales.
  Febrero (`guadalupe13.png`, figuras cortadas a los lados) y noviembre (`img_6441.png`,
  ~234 DPI efectivos) quedan mejor con una versión nueva del artista.
- `fin_arte` se fija a ojo por ilustración; una ilustración nueva necesita su entrada en
  `scripts/arte-2027.json` (sin ella se trata entera como arte esencial y se reduce más).
- Los tests comprueban que el arte esencial queda por encima del panel, que la ilustración no se
  altera, que no se dibuja nada por encima del panel, que el logo y las celdas están en la zona segura y
  que los QR impresos se leen.
