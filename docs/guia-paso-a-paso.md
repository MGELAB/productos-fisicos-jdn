# Guía paso a paso: calendario JDN 2027 con Printful, Shopify y Beamly

Issue principal: MAT-81 · Proyecto en Linear: `productos-fisicos-jdn`
Investigado el 5 de diciembre de 2026. Los precios y condiciones son los
publicados ese día; verifícalos al contratar.

## Cómo encaja todo

```
Audiencia de los podcasts
        │
        ▼
juandiegonetwork.com (Beamly)  ── muestra el calendario con el «Buy Button» de Shopify
        │  clic en «Comprar»
        ▼
Checkout de Shopify (tienda nueva de JDN)  ── cobra, guarda el cliente, aplica códigos de afiliado
        │  el pedido se envía solo
        ▼
Printful  ── imprime en EE. UU. y envía al cliente
```

Por qué así y no de otra forma: Beamly no vende productos físicos (lo dice su
propia ayuda, [docs.beamly.com/article/80-ecommerce](https://docs.beamly.com/article/80-ecommerce)),
pero su widget «Embed Code» acepta HTML y JavaScript. El Buy Button de Shopify es
exactamente eso: un bloque de código que se pega en una web que no es Shopify.
Decisión completa en [`docs/decisions/0001-arquitectura-printful-shopify-beamly.md`](decisions/0001-arquitectura-printful-shopify-beamly.md).

## Antes de empezar: 4 decisiones tuyas

| # | Decisión | Mi recomendación |
|---|---|---|
| 1 | Aprobar el costo de Shopify (ver paso 1) | Prueba de 1 USD/mes × 3 meses y luego plan Basic |
| 2 | Tamaño(s) del calendario | Solo A4 (8.26″×11.69″) para empezar: más barato y más margen |
| 3 | ¿Semana empieza en domingo o lunes? | Domingo (costumbre en EE. UU. y México). Printful ofrece ambos |
| 4 | ¿Pedir muestra antes de vender? | Sí, aunque retrase unos días: es un producto con 13 imágenes y texto |

> **Ojo con las fechas.** Hoy es 5 de diciembre. Para envíos dentro de EE. UU.,
> Printful marca para ropa el 11 de diciembre (estándar) y el 16 (exprés) como
> fechas límite de pedido para que llegue antes de Navidad; los calendarios
> pueden tener otra fecha, revisa [printful.com/holiday-order-deadlines](https://www.printful.com/holiday-order-deadlines).
> Con arte + muestra, **llegar a Navidad es muy justo**. Llegar a Reyes (6 de
> enero) o vender como «calendario del año» en enero sí es realista.

---

## Paso 1 · Abrir la tienda Shopify (tú, 20 min) — MAT-82

**Tiene costo: no lo activo yo.** Según CLAUDE.md §3 necesito tu aprobación en el chat.

| Plan | Precio | ¿Sirve? |
|---|---|---|
| Prueba | 3 días gratis, luego 1 USD/mes durante 3 meses | Sí, para arrancar |
| Starter | ~5 USD/mes | Tiene Buy Button y productos, pero **sin colecciones ni cuentas de staff**, y no está confirmado que permita Shopify Collabs (fase 2). No lo recomiendo |
| **Basic** | **29 USD/mes pagando anual (~39 USD mensual)** | **Recomendado** |

Además: comisión por cobro con tarjeta (Shopify Payments, aprox. 2.9 % + 0.30 USD
por pedido en EE. UU.; confirma la tarifa en tu panel).

1. Entra a [shopify.com](https://www.shopify.com) → «Empieza gratis». Correo de la tienda: `shop@juandiego.us` (alias al buzón de Mateo; ver MAT-87).
2. País de la tienda: **Estados Unidos**, moneda **USD** (Printful produce este calendario solo en EE. UU.).
   Si te registras desde México, Shopify pone México por defecto por tu IP.
   La IP solo decide los valores iniciales; cámbialo **antes de activar pagos**:
   - En el registro, si pregunta dónde está el negocio, elige *United States*.
   - Si no, en *Settings → Store details*: dirección del negocio en EE. UU.
     (la de JDN) y país *United States*. Moneda de la tienda: *USD*.
   - Shopify Payments EE. UU. pide EIN (o SSN), dirección y cuenta bancaria
     de EE. UU. a nombre de la entidad. Sin eso, la tienda tiene que ser de México.
   - Si ya activaste Payments con México: *Settings → Payments → Manage →
     Deactivate*, cambia el país y vuelve a activarlo (o pide ayuda a soporte).
3. Nombre sugerido: «Tienda Juan Diego Network». El dominio `xxxx.myshopify.com` no se ve casi nunca porque el cliente compra desde la web de Beamly.
4. *Settings → Payments*: activa Shopify Payments (te pedirá datos fiscales y bancarios de JDN).
5. *Settings → Policies*: genera las políticas de envío, devoluciones, privacidad y términos. Shopify tiene plantillas; yo puedo traducirlas y ajustarlas.
6. *Settings → Shipping*: lo deja configurado Printful en el paso 3.
7. Deja comentado en MAT-82 qué plan elegiste (es el registro de la aprobación).

## Paso 2 · Arte del calendario (diseñador o Claude + tú) — MAT-83

Producto: **Printful «Wall Calendar (2027)»**, id 1643 (datos tomados del catálogo público de Printful hoy):

| Variante | Tamaño | Semana empieza | Costo Printful |
|---|---|---|---|
| 52309 | 8.26″×11.69″ (A4) | domingo | 12.19 USD |
| 52308 | 8.26″×11.69″ (A4) | lunes | 12.19 USD |
| 52307 | 11″×17″ | domingo | 19.33 USD |
| 52306 | 11″×17″ | lunes | 19.33 USD |

- Papel 271 g/m², espiral metálica plateada. Se imprime en EE. UU.
- Hacen falta **13 imágenes**: portada + enero a diciembre.
- Descarga la plantilla oficial desde la página del producto en Printful
  (*Product templates*): trae el tamaño exacto en píxeles de cada página.
- **Idioma:** no encontré confirmación de que la cuadrícula de Printful pueda
  salir en español. Revisa la plantilla: si los meses y días vienen en inglés,
  la solución es poner «Enero», «Febrero»… y los días dentro de tu arte.
- Idea de contenido: una imagen y una frase por mes ligada a un podcast de JDN
  (Guadalupe en diciembre, Adviento, Cuaresma, etc.), con un QR al episodio.
  Los QR los puedo generar yo.
- **Derechos:** usa solo imágenes propias o con licencia comercial.

Guarda los archivos finales en `assets/calendario-2027/` de este repo.

## Paso 3 · Conectar Printful con Shopify y publicar (tú, 30 min) — MAT-84

1. En Shopify: *Apps* → busca **Printful: Print on Demand** → instalar (gratis).
   Acepta los permisos (productos, pedidos, tema).
2. Crea la cuenta de Printful con el mismo correo de JDN. Plan **Free** (el
   plan Growth de 24.99 USD/mes no hace falta).
3. *Printful → Billing*: añade la tarjeta de JDN. Printful cobra el costo de
   producción + envío **cada vez que entra un pedido**; no hay cuota fija.
4. *Printful → Stores → (tu tienda Shopify) → Add product* → busca «Wall Calendar (2027)».
5. Sube las 13 imágenes, elige variante(s) y genera los mockups.
6. Título, descripción en español y precio (abajo). *Submit to store*.
7. *Printful → Settings → Shipping*: deja las tarifas de Printful (el cliente paga el envío).
8. Pide **una muestra** (*Order samples*; Printful suele hacer descuento en
   muestras). Costo aprox.: 12.19 USD + envío. Es un gasto: confírmalo en MAT-84.

### Precio sugerido y margen (estimado)

| Variante | Precio de venta | Costo Printful | Comisión de pago (~2.9 % + 0.30) | Te queda por unidad |
|---|---|---|---|---|
| A4 | 24.99 USD | 12.19 | ~1.02 | **~11.78 USD** |
| 11″×17″ | 34.99 USD | 19.33 | ~1.31 | **~14.35 USD** |

Supone que el cliente paga el envío aparte. Si das 15 % de comisión a un
afiliado en la fase 2, resta ~3.75 USD por calendario A4.

## Paso 4 · Ponerlo en juandiegonetwork.com (tú o Claude, 20 min) — MAT-85

Mismo método que la landing de diciembre (MAT-78): widget «Embed Code» de Beamly.

1. En Shopify: *Sales channels → «+» → Buy Button* (canal gratis).
2. *Create Buy Button → Product Buy Button* → elige el calendario.
3. Diseño: botón con colores de JDN; acción del clic: **«Open product details»**
   (abre una ficha con fotos) o **«Direct to checkout»** (más rápido). Texto: «Comprar calendario».
4. *Next → Copy code*.
5. En Beamly: crea una página nueva, slug sugerido `tienda`.
6. Arrastra el widget **Embed Code** y pega el código. Ojo: Beamly no ejecuta
   JavaScript dentro del editor; el botón **solo se ve en la página publicada**.
7. Encima del botón: un texto corto y la imagen de portada (o pídeme una
   sección completa; si lleva diseño propio, pasa por Stitch según CLAUDE.md §4).
8. Publica y añade «Tienda» al menú o al pie.
9. **Prueba obligatoria:** compra completa en iPhone (Safari) y Android
   (Chrome). Hay reportes de Buy Buttons que fallan en Safari de iOS. Si pasa,
   cambia el botón por un enlace directo a la ficha del producto en Shopify
   (`https://<tu-tienda>.myshopify.com/products/calendario-jdn-2027`), que
   funciona siempre.
10. Puedes hacer el pedido de prueba con un código de descuento del 100 % y
    luego cancelarlo en Shopify antes de que Printful lo produzca (en
    Printful puedes poner los pedidos en espera: *Settings → Orders → Manual approval*).

---

## Fase 2 · Enlaces de afiliado — MAT-86

Decisión completa en [`docs/decisions/0002-afiliados-shopify-collabs.md`](decisions/0002-afiliados-shopify-collabs.md).

**Recomendado: Shopify Collabs** (app oficial de Shopify).

- Gratis de instalar. Cobra **2.9 %** sobre las comisiones que pague automáticamente.
- Cada persona recibe **su enlace y su código de descuento**.
- Las comisiones se pagan solas a través de la factura de Shopify.
- Requiere plan Basic o superior (no está confirmado en Starter).

Pasos:

1. *Apps* → instala **Shopify Collabs**.
2. **Lo primero:** desactiva «Open Access» (según una reseña de la tienda de
   apps viene activado y deja entrar a cualquiera sin aprobación).
3. Crea un programa **por invitación**: comisión (por ejemplo 15 % o 3 USD por
   calendario) y, si quieres, un descuento para su audiencia (por ejemplo 10 %).
4. Invita a cada persona por correo. Ellos crean su cuenta de Collabs y
   reciben su enlace y su código.
5. Prueba un pedido con el enlace de uno de ellos.

**Alternativa sin app (cero costo extra):** un código de descuento por persona
(*Discounts → Create*, por ejemplo `PADRELALO10`) y un reporte mensual de ventas
por código (*Analytics → Reports → Sales by discount*). Tú pagas las comisiones a
mano. Sirve si son pocas personas. Los códigos los puedo crear yo en lote por la API.

Para empezar la fase 2 necesito de ti: la lista de personas, la comisión y si
habrá descuento para sus audiencias.

---

## Qué puedo hacer yo (Claude) y qué no

Resumen; detalle en [`docs/conectar-claude.md`](conectar-claude.md).

| Tarea | ¿Claude? | Qué hace falta |
|---|---|---|
| Crear la cuenta de Shopify y aceptar el pago | No | Lo haces tú (pago y datos fiscales) |
| Configurar la tienda, productos, descripciones, políticas, códigos de descuento | **Sí** | Shopify CLI autorizado en tu computadora (ver `docs/conectar-claude.md`) |
| Instalar la app de Printful y crear el producto del calendario | Parcial | Lo creas tú en Printful (5 min); yo reviso precios, envíos y pedidos por API con un token de Printful |
| Preparar el arte, QR y textos | Sí | Tus imágenes o tu visto bueno al tema |
| Pegar el Buy Button en Beamly | No por API | Beamly no tiene API/MCP. Lo pegas tú (2 min) o yo con Claude en Chrome |
| Crear el programa de Collabs | No | Sin API pública. Lo haces tú; yo preparo textos e invitaciones |

---

## Actualización 6 dic 2026

- **Proveedor:** solo Printful para todos los países (ADR 0003). Gelato y una tirada local en México quedan para más adelante.
- **Tienda:** `81nvqe-w1.myshopify.com`, plan Basic, USD, EE. UU. Claude está conectado por Shopify CLI.
- **Mercados:** «United States» y «Internacional» (233 países en USD, sin Rusia, Bielorrusia, Ecuador, Cuba, Irán, Siria ni Corea del Norte, a los que Printful no envía). MAT-90.
- **Envíos:** se completan cuando Printful sincronice el calendario y cree su perfil de envío. Hasta entonces la tienda solo envía a EE. UU.
- **Calendario:** formato 11″×17″ (producto Printful 1643); se prepara en otra sesión (MAT-83, MAT-84, MAT-89).
