# 0005 · QR por día a episodios de Spotify, generados con segno

Fecha: 2026-12-07 · Estado: **aceptada** (Mateo, 6–7 dic 2026) · Issue: MAT-89

## Contexto

- Cada fiesta con episodio de JDN lleva en su celda un código QR que, al escanearlo con el
  teléfono, abre el episodio. En 2027 son 61 días con QR (`scripts/fiestas-2027.json`).
- Los episodios viven en 97 feeds RSS de JDN en Captivate y están publicados en Spotify.
- El QR va impreso en una celda de ~448 × 285 px (1.49″ × 0.95″ a 300 DPI) junto al número del
  día y el nombre de la fiesta, así que tiene que ser pequeño y aun así leerse bien.
- Regla del proyecto: cero costo sin aprobación y no añadir dependencias sin justificarlas.

## Opciones consideradas

### Destino del QR

1. **Feed RSS o archivo de audio directo.** Descartado: un feed no se reproduce al escanearlo;
   haría falta un front propio (una página que lea el feed y reproduzca el episodio), que
   habría que construir, alojar y mantener.
2. **Episodio en Spotify** (`https://open.spotify.com/episode/<id>`). Se abre en la app o en
   el navegador, sin nada propio que mantener.

### Cómo obtener los enlaces de Spotify

1. **Web API de Spotify.** Descartado: crear una app de desarrollador exige una cuenta Premium,
   es decir, un costo.
2. **Páginas públicas de Spotify**, sin sesión: navegador automatizado sobre la página de cada
   programa, con scroll hasta cargar todos los episodios. Sin costo ni API.

### Librería de QR

1. `qrcode`: la alternativa más común y también gratuita; no aporta nada que segno no tenga.
2. **`segno`**: Python puro, licencia BSD, sin dependencias propias; deja fijar el nivel de
   corrección y la zona de silencio exactos y exporta la matriz de módulos.

## Decisión

- QR al **episodio en Spotify**. Los 63 enlaces (61 con QR más dos alternativas, 01-02b y
  11-30b) están en `docs/calendario/enlaces-spotify-2027.tsv`, sacados de las páginas públicas.
  Control: el número de episodios leído en Spotify coincide con el del feed RSS de cada programa.
- QR generados con **`segno`** (`segno>=1.6` en `requirements.txt`) en `imagen_qr` de
  `scripts/calendario.py`:
  - Corrección **M** (`boost_error` solo la sube si cabe en la misma versión; con estas URLs se
    queda en M).
  - Todas las URLs dan **versión 4** (33 × 33 módulos).
  - **6 px por módulo** (0.02″): el símbolo mide **198 px (0.66″)**; con 2 módulos de zona de
    silencio en blanco, el recuadro mide 222 px. La celda alrededor es clara.
  - Negro sobre blanco, escalado con vecino más próximo (bordes nítidos).
- Junto al QR va el ícono de audífonos y la palabra «Escucha» (ADR 0006).

## Consecuencias

- Sin costo: ni API ni hosting ni front propio.
- Si Spotify cambia o borra un episodio, el QR impreso queda roto; no hay redirección propia
  que permita corregirlo después de imprimir. Revisar los 61 enlaces antes de cada tirada.
- Los tests comprueban que cada día «QR» tiene URL de episodio de Spotify igual a la del TSV, que
  el QR se pega en su sitio y, si `opencv-python-headless` está instalado, que los QR impresos
  se decodifican (opencv solo se usa para verificar; no es dependencia del proyecto).
- Quien no use Spotify no puede escuchar desde el QR; el pie de cada mes remite a
  juandiegonetwork.com.
