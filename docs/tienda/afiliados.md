<!-- Borrador para revisión de Mateo (MAT-86). No publicado. -->

# Kit de afiliados (fase 2)

Decisión: [`docs/decisions/0002-afiliados-shopify-collabs.md`](../decisions/0002-afiliados-shopify-collabs.md).

## Lo que tienes que decidir

| Decisión | Opciones | Sugerencia |
|---|---|---|
| Comisión | % de la venta o monto fijo | Monto fijo: **3 USD por calendario** (fácil de explicar; ~25 % del margen A4) |
| Descuento para su audiencia | Sí / no | **10 %** con su código (ayuda a que la gente use el código) |
| Herramienta | Shopify Collabs / códigos manuales | Collabs si son más de 5 personas; códigos manuales si son pocas |
| Pago | Automático (Collabs) / manual mensual | — |

Margen de referencia (A4 a 24.99 USD): ~11.78 USD. Con 10 % de descuento y
3 USD de comisión quedan ~6.35 USD por calendario (22.49 − 12.19 − ~0.95 de comisión de pago − 3).

## Cómo funcionan los enlaces

- Los enlaces de afiliado llevan a la **tienda online de Shopify**
  (`81nvqe-w1.myshopify.com`), no a la página de Beamly. Por eso la tienda
  online tiene que verse bien (ver MAT-88).
- Con códigos manuales, Shopify permite enlaces que aplican el código solo:
  `https://81nvqe-w1.myshopify.com/discount/CODIGO?redirect=/products/calendario-2027`.
- Los códigos los puedo crear yo en lote con el CLI cuando tengas la lista.

## Correo de invitación (plantilla)

> **Asunto:** Te invitamos a compartir el calendario 2027 de Juan Diego Network
>
> Hola, [NOMBRE]:
>
> Este año sacamos el **Calendario Juan Diego Network 2027**: [TEMA EN UNA FRASE].
>
> Nos encantaría que nos ayudes a darlo a conocer. Te preparamos:
>
> - Tu enlace personal: [ENLACE]
> - Tu código: **[CODIGO]**, que le da a tu audiencia un [10] % de descuento.
>
> Por cada calendario que se venda con tu enlace o tu código recibes [3 USD].
> [Te pagamos cada mes / Collabs te paga automáticamente].
>
> Te mandamos imágenes y un texto listo para tus redes.
>
> ¡Gracias por sumarte!
> Juan Diego Network · shop@juandiego.us

## Texto listo para redes (para los afiliados)

> Ya está el calendario 2027 de @juandiegonetwork 🗓️ [TEMA EN UNA FRASE].
> Con mi código **[CODIGO]** tienes [10] % de descuento: [ENLACE]

## Por completar

- [ ] Lista de personas (nombre, correo, red principal).
- [ ] Comisión y descuento.
- [ ] Imágenes para redes (cuando estén los mockups).
