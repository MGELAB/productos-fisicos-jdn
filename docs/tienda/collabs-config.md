# Configuración de Shopify Collabs para los ilustradores (MAT-86)

Instrucciones para quien la haga en el admin de Shopify (Mateo, o Claude con el navegador de Mateo).
Collabs no tiene API: se configura solo desde su pantalla.

## Reglas de negocio (no cambiar sin recalcular)

- **Comisión: 11 %** del precio del calendario (2.97 USD por calendario). Es el máximo con el que
  ningún pedido sale en pérdida mientras Printful nos cobre sales tax (no hay certificado de reventa).
  Si Printful aprueba el certificado, se puede subir a **14 %** (3.78 USD). Detalle de cuentas en MAT-86.
- **La comisión solo sobre el producto**, sin envío ni impuestos. Si la pantalla muestra que incluye
  envío, **detenerse**: con envío internacional se pierde dinero.
- **Sin código de descuento para la audiencia** (0 %). Cualquier descuento sale de la misma utilidad.
- **Open access: apagado.** Solo programa por invitación.
- **Retención de pagos: 30 días o más** (Collabs → Payments → Settings), para que los reembolsos
  anulen la comisión antes de pagarla.

## Pasos

1. Shopify → **Apps → Shopify Collabs**.
2. Si hay un programa de **Open access** activo → **Deactivate**.
3. Crear un **programa por invitación** (*Invite program*):
   - Nombre: `Ilustradores Calendario Guadalupano 2027`.
   - Producto: solo **Calendario Guadalupano 2027**.
   - Comisión: **11 %**.
   - Descuento para la audiencia: **ninguno**.
   - Regalo o muestra: ninguno por ahora.
4. **Payments → Settings** → retención (*holding period*) **30 días**.
5. Invitar a cada ilustrador (los de la portada). Guardar el enlace de afiliado que Collabs genere para cada uno.

## Ilustradores (créditos de la portada)

@graciayvirtud · @crisdibujante92 · @kevinquirozarte · @pequenaovejita_mx · @cdpelicano · @natiilustra.uy ·
@flordesierto_art · @pau.dibujante · @rolloverasart · @benedicta.atelier · @hechosparaelcielo21 · @Susanaalaman

Hace falta el **correo** de cada uno para invitarlo.

## Riesgos conocidos (ayuda oficial de Collabs, 12 dic 2026)

- La página para creadores decía que Collabs no estaba aceptando registros nuevos.
- El acceso abierto solo admite creadores de EE. UU., Reino Unido y Canadá. Para invitaciones a otros
  países (México, Uruguay…) no está confirmado: probar con un ilustrador de México primero.
- Pagos a creadores: dos veces al mes, mínimo 25 USD acumulados, vía Hyperwallet (PayPal o banco), en USD.
