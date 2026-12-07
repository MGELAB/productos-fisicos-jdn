# 0008 · Cuadrícula sin tapar el arte

Fecha: 2026-12-07 · Estado: **aceptada** (corrección del cliente; pendiente de su visto bueno sobre la muestra) · Issue: MAT-89 · Reemplaza la parte del panel de [0007](0007-arte-a-pagina-completa-y-cuadricula-compacta.md)

## Contexto

- Con ADR 0007 el panel (28.5–31.9 % del corte, con logo de JDN) tapaba arte en enero,
  febrero, mayo, septiembre, octubre y noviembre.
- Cliente, textual: «No, no podemos tapar nada. Tenemos que hacer la cuadrícula más pequeña,
  quita el logo de JDN. Y mira si igual puedes cortar algo arriba; nosotros debemos arreglar
  esto.» Siguen vigentes: no alterar las ilustraciones (solo escala uniforme y recorte), sin
  márgenes ni marcos de color a los lados, sin estirar ni desenfocar.
- Límite físico: el QR no baja de 5 px por módulo (185 px con la zona de silencio), así que una
  fila no baja de 191 px.

## Opciones consideradas

1. Reducir la ilustración para que quepa sobre el panel: descartado (márgenes a los lados).
2. QR más pequeños o sin zona de silencio: descartado (lectura poco fiable).
3. **Panel mínimo y, por mes, solo las palancas que hagan falta** (elegido).

## Decisión

`scripts/calendario.py` y `scripts/composicion.py`:

- **Sin logo de JDN.** El pie «Escanea el código QR…» va a la derecha del título, en la misma
  línea (no ocupa alto propio), con los audífonos delante.
- **Panel mínimo y a sangre por abajo** (bordes redondeados solo arriba, x 269–3503): título a
  64 px, DOM–SÁB a 28 px, encabezado de 119 px; filas de 191 px (QR de 185 px + 3 px de margen);
  la última fila acaba en y 5088, dentro de la zona segura. Celdas de 453 × 191 px; números a
  44 px; etiquetas a 28 px (6.7 pt) en las 12 páginas, mínimo 27 px (6.5 pt). 5 filas = 22.8 %
  del corte; 4 = 19.0 %; 6 = 26.5 %.
- **`inicio_arte` y `fin_arte`** por ilustración (`scripts/arte-2027.json`), medidos sobre cada
  imagen. Para cada mes `elegir_disposicion` prueba, en este orden, y se queda con la primera con
  la que el panel queda al menos 8 px por debajo de `fin_arte`:
  1. tal cual;
  2. título (y pie) en las celdas vacías del principio del mes, si hay 3 o más (ahorra 65 px);
  3. última semana en **celdas partidas «23/30»** con la anterior (ahorra una fila), solo si en
     cada celda partida caben los dos números, sus etiquetas (≤ 2 líneas, ≥ 6.5 pt) y sus QR.
     Con un QR: el QR a la derecha y los audífonos junto al número de su día; los dos días
     separados por una línea. Con QR en los dos días (mayo 23/30): la celda se parte en vertical,
     cada mitad con su número, su etiqueta y su QR debajo; esa fila mide 270 px;
  4. 2 y 3 juntas;
  5. lo mismo **subiendo la ilustración** lo justo (misma escala, cubre el ancho del corte),
     como mucho hasta dejar `inicio_arte` a 1.2 % del alto del corte (61 px) de su borde
     superior. Lo que queda sin arte abajo va tras el panel y, en las franjas de 35 px a sus
     lados, se rellena en espejo del borde inferior.
  Si nada basta, la opción que menos tapa, avisando; `bajo_panel` explica qué queda debajo.
- Las casi cuadradas (octubre, diciembre) no suben: el panel sube hasta donde acaba el arte
  (y ≈ 3650) y sus filas crecen (220 y 264 px), sin hueco entre ambos.

Resultado con el arte actual:

| Mes | Filas | Panel (px / % corte) | Palancas | Sube | ¿Tapa arte? |
|---|---|---|---|---|---|
| Ene | 6 | 1354 / 26.5 % | — | 0 | No (fin 0.73: rosas desenfocadas debajo) |
| Feb | 4 | 972 / 19.0 % | «21/28» | 130 px (fondo turquesa liso) | Solo el manto con estrellas bajo la pancarta (llega al borde) |
| Mar | 5 | 1163 / 22.8 % | — | 0 | No |
| Abr | 5 | 1163 / 22.8 % | — | 0 | No |
| May | 5 | 1177 / 23.1 % | título en celdas, «23/30» (2 QR), «24/31» | 0 | No |
| Jun | 5 | 1163 / 22.8 % | — | 0 | No |
| Jul | 5 | 1098 / 21.5 % | título en celdas | 0 | **Sí**: mitad baja del petate (693 px) |
| Ago | 5 | 1163 / 22.8 % | — | 0 | No |
| Sep | 4 | 907 / 17.8 % | título en celdas, 5 celdas partidas | 0 | Contornos bajos de nubes y la firma original (en el borde inferior); la firma se repite encima del panel |
| Oct | 6 | 1528 / 29.9 % | panel hasta el fin del arte | 0 | No |
| Nov | 5 | 1163 / 22.8 % | — | 0 | **Sí**: cinturón, lazo y parte baja del vestido (≈ 1050 px) |
| Dic | 5 | 1527 / 29.9 % | panel hasta el fin del arte | 0 | No |

## Consecuencias

- Diez meses sin arte esencial tapado; febrero y septiembre solo tapan lo que está en el borde
  inferior (manto con estrellas; nubes y firma), que ningún panel abajo puede evitar.
- Septiembre (petición del cliente al aprobar el diseño): la firma «ro Noueras», que queda bajo el
  panel, se repite encima. `firma` en `scripts/arte-2027.json` copia solo su trazo (alfa según
  cuánto más oscuro es que el fondo local, sin fondo ni halo) al 90 % sobre la nube rosa de abajo
  a la derecha, a ≈ 49 px del panel y dentro de la zona segura; el resto de la ilustración no cambia.
- Julio y noviembre tienen figura u objeto hasta el borde inferior: no hay solución sin otra
  versión del arte. Propuesta: pedir a los artistas una versión con ≈ 1100 px (≈ 3.7 in) de
  fondo abajo, o con la figura más arriba; si no, aceptarlo (el rostro y las figuras quedan a la
  vista). Subir no sirve: arcos y rayos tocan el borde de arriba.
- Diseño menos uniforme: en mayo, julio y septiembre el título va dentro de la cuadrícula; en
  febrero, mayo y septiembre hay celdas partidas; mayo tiene una fila más alta.
- Febrero pierde 130 px de su fondo turquesa liso por arriba; el halo queda a 61 px del corte.
- Los 61 QR se decodifican (opencv) en las páginas generadas, incluidos los de celdas partidas;
  sin prueba de impresión real.
