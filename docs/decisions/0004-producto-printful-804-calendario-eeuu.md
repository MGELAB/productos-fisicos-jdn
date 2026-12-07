# 0004 · Producto Printful 804 («Wall Calendar (blank)») y calendario litúrgico de EE. UU.

Fecha: 2026-12-07 · Estado: **aceptada** (Mateo, 7 dic 2026: producto 804 y calendario de EE. UU.) · Issue: MAT-89

## Contexto

- El calendario lleva las principales fiestas litúrgicas y, donde haya episodio de JDN,
  un QR dentro del día que lleva al podcast (instrucción de Mateo, 6 dic 2026).
- La audiencia es hispana: meses, días y fiestas tienen que ir en español.
- Printful tiene dos calendarios de pared 11″ × 17″ (`docs/tienda/especificaciones-impresion.md`):
  - **1643 «Wall Calendar (2027)»:** Printful imprime su propia cuadrícula sobre la mitad
    de abajo de cada mes, encima del arte y con fondo semitransparente. Solo se elige si la
    semana empieza en domingo o lunes. El idioma no está confirmado (casi seguro inglés) y
    no se puede escribir dentro de los días. 19.33 USD.
  - **804 «Wall Calendar (blank)»:** 13 páginas sin fechas, cada una un archivo propio de
    3772 × 5250 px a 300 DPI. La cuadrícula la ponemos nosotros. 19.72 USD (39 centavos más).
- La Iglesia de México y la de EE. UU. tienen calendarios distintos (Epifanía, Ascensión,
  Corpus Christi, rango de Guadalupe y fiestas propias de México). Printful produce este
  calendario solo en EE. UU. (ADR 0003) y la tienda Shopify es de EE. UU.

## Opciones consideradas

1. **Producto 1643** con la cuadrícula de Printful. Descartado: no permite fiestas ni QR en los
   días, la cuadrícula probablemente sale en inglés y tapa la mitad de abajo del arte.
2. **Producto 804** con cuadrícula propia en español generada por `scripts/calendario.py`.
3. Calendario litúrgico de **México**, de **EE. UU.** o una mezcla.

## Decisión

- **Producto 804** (opción 2): cada página la genera `scripts/calendario.py` con Pillow, con meses,
  días y fiestas en español, semana de domingo a sábado y QR en los días con episodio.
- **Calendario litúrgico de EE. UU.:** Epifanía el domingo 3 de enero, Ascensión el domingo 9 de
  mayo y Corpus Christi el domingo 30 de mayo; Nuestra Señora de Guadalupe como fiesta (F). No
  van las fiestas propias de México (San Felipe de Jesús, Jesucristo Sumo y Eterno Sacerdote,
  Santa Rosa de Lima el 30 de agosto). Las 75 fechas están en `scripts/fiestas-2027.json` y en
  `docs/calendario/fiestas-liturgicas-2027.md`.

## Consecuencias

- 0.39 USD más por calendario que el 1643; sin costo fijo nuevo.
- Somos responsables de la cuadrícula: fechas, Pascua (28 de marzo de 2027) y fiestas móviles
  se calculan en el script y los tests comprueban días de la semana, fechas móviles y que el
  JSON coincide con el documento de fiestas.
- La portada también es un archivo de 3772 × 5250 px; zona segura x 289–3483, y 281–5090.
- Algunas ilustraciones se pensaron para el 1643 (fondo que se desvanece abajo para la
  cuadrícula de Printful); su composición sobre el 804 se resuelve en el ADR 0006.
- `docs/guia-paso-a-paso.md` y `docs/tienda/producto-calendario-2027.md` aún citan el 1643 y hay
  que actualizarlos cuando se cree el producto en Printful.
- Para vender en México con su calendario litúrgico haría falta otra versión del calendario.
