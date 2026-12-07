# 0001 · Printful + Shopify + Buy Button en Beamly

Fecha: 2026-12-05 · Estado: propuesta (pendiente de aprobación del costo en MAT-82) · Issue: MAT-81

## Contexto

JDN quiere vender un calendario impreso a la audiencia de sus podcasts. La web
oficial, juandiegonetwork.com, vive en Beamly. Mateo pidió usar Printful para
producir y una tienda Shopify nueva para vender.

Hechos verificados:

- Beamly no vende productos físicos; remite a integraciones de terceros
  ([docs.beamly.com/article/80-ecommerce](https://docs.beamly.com/article/80-ecommerce)).
- El widget «Embed Code» de Beamly acepta HTML, CSS y JavaScript
  ([docs.beamly.com/article/69-adding-custom-code](https://docs.beamly.com/article/69-adding-custom-code)).
- El Buy Button de Shopify está pensado para webs que no son Shopify; el
  carrito y el checkout corren en Shopify.
- Printful tiene app oficial para Shopify, gratis; cobra producción + envío por pedido.
- El calendario 2027 de Printful (id 1643) se produce solo en EE. UU.

## Opciones consideradas

1. **Shopify (checkout) + Printful (producción) + Buy Button en Beamly.**
2. Tienda Shopify independiente y solo un enlace desde Beamly.
3. Vender directo en la tienda de Printful (Quick Stores) sin Shopify.
4. Otra plataforma integrada (Etsy, Fourthwall, etc.).

## Decisión

Opción 1, con la opción 2 como respaldo: si el Buy Button falla en algún
navegador, se enlaza a la ficha del producto en Shopify.

Plan de Shopify: Basic. Starter no tiene colecciones ni cuentas de staff y no
está confirmado que permita Shopify Collabs, que se necesita en la fase 2.

## Consecuencias

- Costo fijo: plan de Shopify (1 USD/mes × 3 meses de prueba, luego ~29–39 USD/mes).
  Costo variable: producción y envío de Printful por pedido + comisión de pago.
- El cliente compra sin salir de la web de JDN (el checkout se abre en Shopify).
- Shopify guarda clientes y pedidos; permite afiliados en la fase 2.
- La tienda sirve para futuros productos (tazas, ropa, libros) sin cambiar la arquitectura.
- Riesgo: reportes de Buy Buttons que fallan en Safari de iOS. Mitigación: prueba en dispositivos reales y enlace directo como respaldo.
