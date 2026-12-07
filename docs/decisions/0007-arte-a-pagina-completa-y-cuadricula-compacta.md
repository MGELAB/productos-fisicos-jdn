# 0007 · Arte a página completa y cuadrícula compacta

Fecha: 2026-12-07 · Estado: **aceptada; el panel, reemplazado por [0008](0008-cuadricula-sin-tapar-el-arte.md)** · Issue: MAT-89 · Reemplaza en parte a [0006](0006-composicion-de-las-paginas-del-calendario.md)

## Contexto

- Corrección del cliente, textual: «Todas las imágenes en teoría están en el mismo tamaño pero
  tú estás haciendo el calendario demasiado grande y por eso toca hacer hacia los lados el tema
  de expandir la imagen.» Además: no cambiar nada de las ilustraciones; nada de márgenes ni
  marcos de color; la cuadrícula no debe tapar el arte esencial (los artistas dejaron fondo
  abajo para ella); la misma cuadrícula (panel crema, tipografías, colores, QR, audífonos, logo
  de JDN centrado debajo), solo más chica.
- Las ilustraciones miden 3300 × 5100 px = 11 × 17 in a 300 DPI: son la página completa. La
  línea de corte del producto 804 es de 3305 × 5103 px (x 234–3539, y 74–5177).
- Con ADR 0006 el panel ocupaba el 41.7 % del alto; para no tapar el arte, la ilustración se
  reducía al 65–87 % y los laterales se rellenaban estirando y desenfocando su fondo. Eso es lo
  que el cliente rechaza.

## Opciones consideradas

1. **Seguir reduciendo el arte** con un panel más bajo. Descartado: sigue habiendo laterales
   inventados y el cliente pidió que no se toque la ilustración.
2. **Arte a página completa y panel compacto encima, abajo, sobre el fondo** que dejaron los
   artistas, aceptando que en algunos meses tape un poco de arte (y diciéndolo).

## Decisión

Opción 2 (`scripts/composicion.py`, `scripts/calendario.py`):

- **Arte a página completa.** Escala uniforme para que la ilustración cubra exactamente la línea
  de corte (≈1.0015 para 3300 × 5100), centrada. Dentro del corte se ve la ilustración entera,
  sin recortes ni alteraciones (solo el reescalado LANCZOS). El sangrado de fuera del corte
  (~234 px a los lados, ~74 arriba y abajo) se rellena **en espejo** de los bordes de la propia
  ilustración, sin desenfoque. Ya no hay reducción ni extensión lateral visible.
- **Casos especiales.** Julio (3371 × 5171) trae sangrado propio: la parte útil de 3300 × 5100
  cubre el corte y su sangrado real cae en el sangrado de la página. Abril (3307 × 5100) cubre
  el corte con 2 px de sobra a los lados. Noviembre (2116 × 3325) se escala ×1.56 para cubrir el
  corte: **~192 DPI efectivos** (superado: el cliente envió después un original de 3300 × 5100,
  ≈ 300 DPI; ver ADR 0008, revisión 3). Octubre (3300 × 3570) y diciembre (2904 × 3142) no llegan al
  alto: van a todo el ancho del corte, pegadas arriba, y bajan hasta y ≈ 3650, por debajo del
  borde superior del panel (3484 en octubre, 6 semanas; 3654 en diciembre, 5 semanas: quedan
  4 px que se rellenan continuando el color del borde inferior, invisibles). Lo que queda debajo
  del arte en esos dos meses (tras el panel, y en las franjas de 35 px a sus lados y 67 px
  debajo) continúa el color del borde inferior.
- **Panel compacto**, el mismo estilo (crema opaco, esquinas de 56 px, Montserrat y Lato, mismos
  colores), de x 269 a 3503 y con el fondo en y 5110:
  - Meses de 6 semanas (enero, mayo, octubre): filas de 210 px (0.70″), panel de 1626 px =
    **31.9 %** del alto del corte (borde superior en y 3484).
  - Meses de 5 semanas: filas de 218 px y el panel más bajo, 1456 px = **28.5 %** (borde en
    y 3654), para tapar menos arte.
  - Celdas de 448 × 210/218 px. QR a la derecha de la celda, **5 px por módulo**, versión 4,
    nivel M, zona de silencio de 2 módulos: 185 px (0.62″) con la zona de silencio, símbolo de
    165 px (0.55″). Audífonos (34 px) a la izquierda del QR, a la altura del número; se quita la
    palabra «Escucha» (la leyenda al pie lo explica). Número (50 px) y nombre de la fiesta a la
    izquierda; etiquetas a 30 px (7.2 pt) en las 12 páginas, mínimo permitido 27 px (6.5 pt).
  - Título «Mes 2027» a 80 px, cabecera DOM–SÁB a 36 px, pie «Escanea…» a 28 px (6.7 pt), logo
    de JDN de 270 px (0.9″) centrado debajo, dentro de la zona segura.
- **`fin_arte` revisado** con el arte a escala completa. Cuando el panel baja de `fin_arte`, la
  entrada de `scripts/arte-2027.json` dice en `bajo_panel` qué queda tapado, y los tests lo
  exigen. Hoy: enero («Virtud» y las rosas nítidas bajo la imagen de la tilma), febrero (la
  pancarta «Abrazar la vida como viene»), mayo (base del emblema y rosas bajas del marco),
  septiembre (punta del manto, rayos y firma), octubre (franja baja del pedestal) y noviembre
  (lazo negro y parte baja del vestido).

## Consecuencias

- Las ilustraciones se ven enteras y como las entregaron, sin laterales inventados; sin costo
  (todo Pillow).
- El panel tapa la franja baja de cada ilustración (desde el 67 % o el 70 % de su alto). En la
  mayoría es fondo; en febrero tapa la pancarta con texto del artista: la única salida sin
  reducir el arte es una versión del artista con la pancarta más arriba, o aceptarlo.
- El QR es más pequeño (5 px/módulo): los 61 se decodifican en los archivos generados (opencv),
  pero no se ha probado una impresión real.
- Noviembre sigue a ~192 DPI: mejor con un original de más resolución (resuelto: ADR 0008,
  revisión 3).
