# Especificaciones de impresión: calendario de pared Printful

Issue: MAT-83. Investigado el 5 dic 2026. Fuente principal: la plantilla oficial
de Printful ([Wall Calendar Template.zip](https://printful.s3-accelerate.amazonaws.com/upload/guideline/Wall%20Calendar%20Template.zip)),
medida píxel a píxel.

## Archivos

| Dato | Valor |
|---|---|
| Tamaño de cada archivo (portada y meses, ambos tamaños) | **3772 × 5250 px a 300 DPI** (lienzo de 12.5″ × 17.5″) |
| Formato | JPG o PNG, **sRGB**, 300 DPI o más |
| Archivos | 13: portada + enero … diciembre |
| Peso máximo | No confirmado |

- 11″ × 17″: la línea de corte mide ~3305 × 5103 px; el resto es sangrado.
- A4: usa el mismo lienzo; la línea de corte mide ~3561 × 5039 px y Printful
  reduce el arte al imprimir (deducido de la plantilla).

## Dos productos posibles

### A) «Wall Calendar (2027)», producto 1643: la cuadrícula la pone Printful

- Printful imprime los días encima de tu arte, sobre un fondo semitransparente.
  No se puede cambiar.
- En cada mes, tu imagen va en la **mitad de arriba** (zona aprox. x 289–3483,
  y 281–2488 px). La cuadrícula va en la mitad de abajo (y 2558–5090 px).
- Única opción de la cuadrícula: semana desde domingo o lunes.
- **Idioma de la cuadrícula: no confirmado; casi seguro en inglés.**
- Costo: A4 12.19 USD · 11″×17″ 19.33 USD.

### B) «Wall Calendar (blank)», producto 804: página completa tuya

- 12 páginas sin fechas: tú pones la imagen **y** la cuadrícula.
- Permite meses y días **en español** y marcar fiestas (Guadalupe, Navidad, Semana Santa…).
- Costo: A4 12.43 USD · 11″×17″ 19.72 USD (24 centavos más).

**Recomendación:** si la audiencia es hispana, usar **B** con la cuadrícula en
español. Las cuadrículas de 2027 las puedo generar yo con un script a partir de
tus imágenes (`scripts/` en este repo).

## Portada

Página aparte, sin cuadrícula. Zona segura: ~0.7″ hacia dentro desde el corte.
La contraportada no está documentada.

## Tiempos

- Producción: 2–5 días hábiles. Envío en EE. UU.: 1–8 días hábiles
  ([printful.com/custom-calendars](https://www.printful.com/custom-calendars)).
- Muestras con 20 % de descuento según la ayuda de Printful; no confirmado que
  aplique a calendarios.
