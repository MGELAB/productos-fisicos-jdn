<!-- Borrador para revisión de Mateo (MAT-85). No publicado. -->

# Página de la tienda en juandiegonetwork.com (Beamly)

## Enfoque

La página se arma con los widgets propios de Beamly (título, imagen, texto) y
solo el botón de compra va en un widget «Embed Code». Así no hace falta diseñar
una interfaz nueva: se usa el estilo que ya tiene la web. Si más adelante se
quiere una página con diseño propio, pasa primero por Stitch (CLAUDE.md §4).

- Slug sugerido: `tienda`
- Título SEO: «Tienda | Juan Diego Network»
- Imagen SEO (vista previa en WhatsApp): la portada del calendario.

## Estructura

1. **Título:** Calendario Juan Diego Network 2027
2. **Imagen:** mockup de Printful del calendario colgado en la pared.
3. **Texto:**

   > Un año entero con [TEMA]. Cada mes, una imagen y [una frase / un episodio]
   > para acompañarte en 2027.
   >
   > Impreso en Estados Unidos y enviado a tu casa.

4. **Embed Code:** el Buy Button de Shopify (ver abajo).
5. **Texto pequeño:** «Envíos solo dentro de Estados Unidos por ahora.
   ¿Dudas? Escríbenos a shop@juandiego.us».

## Cómo generar el Buy Button (Shopify, cuando el producto exista)

1. Shopify → *Sales channels* → «+» → **Buy Button** → instalar (gratis).
2. *Buy Button* → *Create a Buy Button* → *Product Buy Button* → el calendario.
3. Opciones:
   - *Layout*: «Basic» o «Classic».
   - *Action when customers click*: **«Direct to checkout»** (más simple en móvil).
   - Texto del botón: «Comprar calendario».
   - Colores: los de JDN.
4. *Next* → *Copy code*.
5. Pégalo en el widget «Embed Code» de Beamly. No se ve en el editor; solo en la página publicada.

## Respaldo si el botón falla en iPhone

Usar un botón normal de Beamly que enlace a
`https://81nvqe-w1.myshopify.com/products/calendario-2027`
(o al dominio propio de la tienda, si se configura).

## Prueba antes de anunciar

- [ ] iPhone (Safari): el botón aparece y llega al checkout.
- [ ] Android (Chrome): igual.
- [ ] Computadora: igual.
- [ ] Pedido de prueba con código de descuento del 100 %, cancelado antes de producción.
