# 0008 · Cuadrícula sin tapar el arte

Fecha: 2026-12-07 · Estado: **aceptada** (diseño aprobado por el cliente; revisado el 2026-12-07 para que el encabezado sea igual en los 12 meses y, de nuevo, para tapar el velo de mayo y dejar 0.5″ bajo la cuadrícula; pendiente de su visto bueno) · Issue: MAT-89 · Reemplaza la parte del panel de [0007](0007-arte-a-pagina-completa-y-cuadricula-compacta.md)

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
  58 px (≈ 14 pt), DOM–SÁB a 28 px, encabezado de 104 px, **idéntico en los 12 meses** (ver
  «Revisión» abajo); filas de 191 px (QR de 185 px + 3 px de margen); la última fila acaba en
  y 5026, a 0.5″ (150 px) de la línea de corte inferior (ver «Revisión 2»). Celdas de 453 × 191 px; números a 44 px; etiquetas a 28 px
  (6.7 pt) en las 12 páginas, mínimo 27 px (6.5 pt). 5 filas = 23.7 % del corte; 4 = 20.0 %;
  6 = 27.4 %.
- **`inicio_arte` y `fin_arte`** por ilustración (`scripts/arte-2027.json`), medidos sobre cada
  imagen. Para cada mes `elegir_disposicion` prueba, en este orden, y se queda con la primera con
  la que el panel queda al menos 8 px (o su `holgura`) por debajo de `fin_arte`:
  1. tal cual;
  1b. subiendo la ilustración lo justo, como en el punto 3 (desde la «Revisión 2»: el cliente
     prefiere subir antes que partir celdas);
  2. última semana en **celdas partidas «23/30»** con la anterior (ahorra una fila), solo si en
     cada celda partida caben los dos números, sus etiquetas (≤ 2 líneas, ≥ 6.5 pt) y sus QR.
     Con un QR: el QR a la derecha y los audífonos junto al número de su día; los dos días
     separados por una línea. Con QR en los dos días (mayo 23/30): la celda se parte en vertical,
     cada mitad con su número, su etiqueta y su QR debajo; esa fila mide 270 px;
  3. lo mismo **subiendo la ilustración** lo justo (misma escala, cubre el ancho del corte),
     como mucho hasta dejar `inicio_arte` a 1.2 % del alto del corte (61 px) de su borde
     superior. Lo que queda sin arte abajo va tras el panel y, en las franjas de 35 px a sus
     lados, se rellena en espejo del borde inferior.
  Si nada basta, la opción que menos tapa, avisando; `bajo_panel` explica qué queda debajo.
- **`velo`** (mayo): ver «Revisión 2».
- Las casi cuadradas (octubre, diciembre) no suben: el panel sube hasta donde acaba el arte
  (y ≈ 3650) y sus filas crecen (222 y 267 px), sin hueco entre ambos.

Resultado con el arte actual (tras la «Revisión 2»; la última fila acaba en y 5026):

| Mes | Filas | Panel (px / % corte) | Palancas | Sube | ¿Tapa arte? |
|---|---|---|---|---|---|
| Ene | 5 | 1210 / 23.7 % | «24/31» | 0 (halo dorado con contorno hasta el borde) | No («Gracia y Virtud» entero, ≈ 300 px sobre el panel) |
| Feb | 4 | 1019 / 20.0 % | «21/28» | 215 px | Solo el manto con estrellas bajo la pancarta; arriba se recortan ≈ 23 px del pico central del halo (≈ 8–10 px de los dos de al lado) |
| Mar | 5 | 1210 / 23.7 % | — | 0 | No |
| Abr | 5 | 1210 / 23.7 % | — | 0 | No |
| May | 6 | 1533 / 30.0 % | panel desde el velo, de lado a lado | 0 | Solo el velo (y lo que la artista pintó bajo él) |
| Jun | 5 | 1210 / 23.7 % | — | 0 | No |
| Jul | 5 | 1210 / 23.7 % | — | 0 | **Sí**: mitad baja del petate y tramo bajo de los arcos (805 px; 62 más que antes) |
| Ago | 5 | 1210 / 23.7 % | — | 0 | No |
| Sep | 4 | 1019 / 20.0 % | 5 celdas partidas | 0 | Puntas de los dos rayos más bajos (≈ 67 y ≈ 30 px), contornos bajos de nubes y la firma original; la firma se repite encima |
| Oct | 6 | 1528 / 29.9 % | panel hasta el fin del arte | 0 | No |
| Nov | 5 | 1210 / 23.7 % | — | 0 | **Sí**: cinturón, lazo y parte baja del vestido (≈ 1100 px; 62 más que antes) |
| Dic | 5 | 1527 / 29.9 % | panel hasta el fin del arte | 0 | No |

## Consecuencias

- Nueve meses sin arte esencial tapado (febrero solo tapa el manto con estrellas del borde
  inferior); septiembre tapa además el extremo de una punta de rayo (≈ 6 px) y, en el borde
  inferior, nubes y firma, que ningún panel abajo puede evitar.
- Septiembre (petición del cliente al aprobar el diseño): la firma «ro Noueras», que queda bajo el
  panel, se repite encima. `firma` en `scripts/arte-2027.json` copia solo su trazo (alfa según
  cuánto más oscuro es que el fondo local, sin fondo ni halo) al 90 % sobre la nube rosa grande de
  abajo a la derecha, bajo el valle entre sus dos lóbulos (destino [2788, 3980] del original; en
  la página, trazo en x 3035–3432 y hasta y 4189), a ≥ 31 px del panel, ≈ 20 px del contorno de
  la nube y dentro de la zona segura; el resto de la ilustración no cambia.
- Julio y noviembre tienen figura u objeto hasta el borde inferior: no hay solución sin otra
  versión del arte. Propuesta: pedir a los artistas una versión con ≈ 1100 px (≈ 3.7 in) de
  fondo abajo, o con la figura más arriba; si no, aceptarlo (el rostro y las figuras quedan a la
  vista). Subir no sirve: arcos y rayos tocan el borde de arriba.
- El encabezado es igual en todos los meses; solo cambia la cuadrícula: en febrero, mayo y
  septiembre hay celdas partidas y mayo tiene una fila más alta.
- Febrero pierde 115 px de su fondo turquesa liso por arriba; el halo queda a 61 px del corte.
- Los 61 QR se decodifican (opencv) en las páginas generadas, incluidos los de celdas partidas;
  sin prueba de impresión real.
- Septiembre pesa ≈ 31 MB aun con la máxima compresión PNG sin pérdida (el script la aplica a
  todo PNG que pase de 29 MB); los demás, 6–22 MB.

## Revisión (2026-12-07): encabezado uniforme

La primera versión tenía una palanca más: el título y el pie en las celdas vacías del principio
del mes (mayo, julio y septiembre), con DOM–SÁB arriba del todo. El cliente la rechazó, textual:
«El de mayo está diferente; si tú ves, los días vienen arriba diferente al resto de meses. Eso
tiene que quedar igual que todos los meses». Se quitó esa palanca (código y tests) y los 12
meses llevan el mismo encabezado: «Mes 2027» a la izquierda con «Escanea…» a la derecha y, debajo,
DOM–SÁB; un test comprueba que sus posiciones son las mismas en todos.

Eso subía 65 px el panel de esos tres meses. Para recuperar parte sin romper la uniformidad, el
encabezado se ajustó igual en todos los meses de 119 a 104 px (título de 64 a 58 px, margen
superior de 16 a 12, de la línea base del título al centro de DOM–SÁB de 32 a 28, de DOM–SÁB a su
línea de 18 a 16; DOM–SÁB sigue a 28 px). Así, respecto a la versión anterior: mayo sube el panel
50 px y sigue sin tapar los botones de rosa (la ilustración no puede subir: ángeles y nubes tocan
el borde de arriba); julio tapa 50 px más del petate; septiembre sube 50 px, tapa ≈ 6 px del
contorno de la punta del rayo más bajo (el dorado queda a la vista) y la firma se reubicó (ver
arriba). Los demás meses bajan el panel 15 px (tapan menos fondo; febrero sube 15 px menos).

## Revisión 2 (2026-12-07): velo de mayo y margen inferior

Cliente, textual: «Solo en mayo sigo viendo como un cosito con transparency alrededor de los
días. Y además de esto sí me gustaría subir un poco el calendario, los días, para que no queden
tan al filo de abajo. Que no sea justo sin margen por el corte. Y ahí es importante que no corte
el dibujo; por ejemplo en febrero sería subir todo para que no corte la pancarta.»

- **Mayo.** La artista pintó un velo azul grisáceo translúcido de lado a lado desde la fila 3570
  del original (0.70; borde horizontal nítido, una fila de antialias). El panel empezaba más abajo
  y dejaba ver una franja de velo, y también los 35 px de velo a cada lado del panel y en sus
  esquinas redondeadas. Nuevo campo `velo` en `scripts/arte-2027.json`: el panel empieza 3 px
  (`SOLAPE_VELO`) por encima del borde del velo (y 3644; el borde cae en 3647.6 de la página) y va
  de lado a lado de la página con esquinas rectas. Ya no hacen falta celdas partidas: 6 filas
  normales de 213 px, con el encabezado igual al de los demás meses. Comprobado en el PNG final:
  la fila 3643 coincide con el arte sin velo (sin rastro de aclarado).
- **Margen inferior.** La última fila acaba en y 5026 (`MARGEN_INFERIOR` = 150 px = 0.5″ de la
  línea de corte) en los 12 meses, en vez de 5088 (88 px). El crema sigue hasta el sangrado. El
  panel sube 62 px en todos los meses; se compensó así:
  - subir la ilustración antes que partir celdas (nuevo orden de `elegir_disposicion`);
  - febrero: `holgura` 20 (aire mínimo entre la pancarta y el panel; la pancarta, con su sombra,
    acaba en 0.838) y `respiro` −0.005 (acepta perder el extremo del halo). Sube 215 px (antes
    115): la pancarta queda entera con 20 px de aire; del halo se recortan ≈ 23 px del pico
    central (contorno incluido) y ≈ 8–10 px de los dos picos vecinos;
  - enero, julio, septiembre y noviembre no pueden subir (halo con contorno, arcos, estrellas y
    rayos tocan el borde de arriba). Enero pasa a «24/31» (5 filas) y no tapa nada nuevo. Julio y
    noviembre no admiten celdas partidas (no caben las etiquetas): tapan 62 px más del petate y
    del vestido. Septiembre ya estaba al mínimo: tapa ≈ 67 px de la punta del rayo más bajo (antes
    ≈ 6) y ≈ 30 px de la punta del rayo de su izquierda;
  - la firma de septiembre ya no cabía sobre la nube (el panel pasa a y 4158 y ninguna zona de
    nube por encima tiene sitio sin pisar contornos): va en el cielo, entre el rayo más bajo y la
    nube grande de la derecha, al 90 %, a ≥ 20 px de cualquier contorno (trazo en la página
    x ≈ 2714–3105, y ≈ 3898–4015: ≈ 143 px sobre el panel, dentro de la zona segura).
  - Marzo, abril, junio, agosto, octubre y diciembre no tapan arte nuevo.
- Los 61 QR se decodifican en los PNG finales (cada uno aislado en una ventana de 240 px
  ampliada ×3, opencv). Septiembre pesa ≈ 30 MB aun con la máxima compresión.

## Revisión 3 (2026-12-07): noviembre en alta resolución

El cliente envió la ilustración de noviembre en mejor resolución: un PDF de 11×17 in con un
único JPEG CMYK de 3300 × 5100 px (perfil ICC «Generic CMYK Profile», marcador Adobe). Sustituye
a `img_6441.png` (2116 × 3325, escalada ×1.56: ≈ 192 DPI efectivos).

- **Extracción y color.** `pdfimages -all` extrae el JPEG tal cual (sin recomprimir). Se pasa a
  sRGB con su propio perfil ICC (Pillow ImageCms, intención perceptual) y se guarda como
  `noviembre_hd.png`, sin nitidez ni otros ajustes. Pillow ya interpreta el CMYK invertido de
  Adobe: los colores coinciden con la versión anterior (cielo azul claro, vestido rosa, manto
  verde; diferencia media por canal ≈ 7/255, algo más saturado el rojo).
- **Encuadre.** Es la misma ilustración, registrada sobre la anterior a escala 0.634: el
  encuadre nuevo es algo más ceñido (le falta ≈ 0.6 % de arriba, ≈ 2 % de abajo y ≈ 0.5–0.7 % de
  cada lado de lo que mostraba la anterior). Con la proporción 11×17 cubre el corte a ×1.0015,
  como las demás: **≈ 300 DPI efectivos**. Lleva visible la firma «@hechosparaelcielo11» sobre
  el manto, a la izquierda, que la versión anterior no tenía.
- **Cuadrícula.** No cambia (5 filas, panel desde y 3967 de la página). Los rayos tocan el borde
  de arriba: no puede subir. El panel tapa desde ≈ 0.76 del original: la franja baja del vestido
  (≈ 90 px por encima del cinturón), el cinturón, el lazo (sus puntas llegan a 0.99), el final del
  cabello, la manga izquierda y el manto. Respecto a la versión anterior, se ven ≈ 43 px más de
  rayos y cielo arriba y el panel tapa ≈ 58 px más de vestido liso (sin cinturón ni lazo, que ya
  quedaban debajo). Rostro, cuello, lazo del cuello y hombros a la vista.
- Los 6 QR de noviembre se decodifican en el PNG final (ventana de 240 px ampliada ×3, opencv);
  los otros 12 PNG son idénticos byte a byte.
