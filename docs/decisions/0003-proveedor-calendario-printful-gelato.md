# 0003 · Proveedor del calendario: Printful, Gelato o ambos

Fecha: 2026-12-06 · Estado: **aceptada** (Mateo, 6 dic 2026: «construyamos todo solo para Printful») · Issues: MAT-90, MAT-89

## Contexto

- Los diseños son 12 ilustraciones de 11″×17″ vertical a página completa
  (`docs/tienda/disenos-recibidos.md`), pensadas para el calendario 11×17 de Printful.
- Mateo quiere vender en EE. UU., México y todos los países posibles, y propuso
  una landing en Beamly que detecte el país y muestre el producto correcto.
- Printful produce calendarios solo en EE. UU.

## Datos (páginas públicas, 6 dic 2026)

Costo puesto en destino de 1 calendario (producto + primer envío), en USD:

| Destino | Printful 11×17 | Gelato (referencia A2 16.5×22″*) |
|---|---|---|
| EE. UU. | **28.12** (19.33 + 8.79) | 29.59 |
| México | **54.62** (19.33 + 35.29, tarifa «resto del mundo», sin confirmar) | Sin datos: **Gelato no lista México para calendarios** |
| Canadá | 39.02 | 33.89 |
| Europa (DE) | 35.42 | 25.64 |
| Reino Unido | 40.12 | 28.83 |
| Australia | 48.42 | 40.27 |

\* El precio exacto del tamaño equivalente de Gelato (Ledger 11×16.5″ en EE. UU./Canadá,
A3 en el resto) solo se ve con sesión iniciada; debería ser menor que el A2.

Otros datos de Gelato:
- Produce calendarios en EE. UU. y Canadá, y en 23 países más (Europa, UK, AU, NZ, BR, CL…).
- Plan gratis: sin descuentos ni tarifas de envío en vivo. Gelato+ cuesta
  19.99–29.99 USD/mes y da hasta 33 % de descuento en producto, no en envío.
- Con PDF propio, la cuadrícula es 100 % nuestra (en español).
- Exige dos productos distintos (EE. UU./Canadá y resto del mundo) y otro recorte del arte:
  Ledger pierde 0.5″ de alto y A3 cambia la proporción.

Fuentes: catálogo y fichas de gelato.com (calendarios, wall calendars US & CA, Wire-O),
ayuda de Gelato (diseño de calendario, planes), printful.com/shipping, api.printful.com/products/1643.

## Opciones

1. **Solo Printful** para todo el mundo.
2. **Printful (EE. UU. y México) + Gelato (Canadá, Europa, UK, Australia)**, con
   landing por país en Beamly y cada producto limitado a su mercado en Shopify.
3. **Solo Gelato.** Se descarta: en EE. UU. no es más barato y no cubre México.
4. **Tirada local en México** además de 1 o 2.

## Recomendación

- **Fase 1: solo Printful** (opción 1). El arte ya está hecho para su formato, hay un solo
  producto y una sola página en Beamly, sin detectar el país. Es lo más rápido para la temporada.
- **México:** ninguno de los dos produce calendarios allá, así que la landing por país no
  abarata México. Si México importa, la vía es una **tirada local** (opción 4), que se decide aparte.
- **Fase 2 (si llegan pedidos de Canadá o Europa):** añadir Gelato para esos mercados (opción 2).
  Ahorra unos 5–10 USD por calendario, pero requiere otro recorte del arte y otro producto.

## Decisión

Solo Printful para todos los países. México y Gelato quedan para después.

## Consecuencias

- Fase 1 sin costo fijo nuevo. El cliente internacional paga más envío.
- La landing por IP se pospone hasta que exista un segundo proveedor.
