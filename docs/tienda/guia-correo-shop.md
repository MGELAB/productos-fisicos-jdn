# Guía para dummies: shop@juandiego.us dentro de tu mismo Gmail (MAT-87)

**Qué vamos a lograr:**
- Lo que llegue a `shop@juandiego.us` aparece en **tu Gmail de siempre**.
- Desde ese mismo Gmail puedes **responder como** `shop@juandiego.us`.
- No tienes que revisar ningún otro buzón.

**Cómo:** el correo de juandiego.us vive en el cPanel del hosting. Ahí creamos la cuenta `shop@`
(solo para tener usuario y contraseña) y le decimos que **reenvíe todo a tu Gmail**. Luego le decimos a
Gmail que **envíe** como esa dirección usando el servidor del cPanel.

Tiempo total: unos 15 minutos. Ten abiertas dos pestañas: **cPanel** y **Gmail**.

---

## Parte A · En cPanel: crear la cuenta shop@ (3 min)

1. Entra a tu **cPanel** (el mismo donde ves juandiegonetwork).
2. En el buscador de arriba escribe **Email Accounts** y ábrelo.
3. Clic en el botón azul **+ Create** (Crear).
4. **Domain** (Dominio): en el menú elige **juandiego.us**.
   - ⚠️ Si `juandiego.us` **no aparece** en ese menú, detente y avísame: ese dominio está en otro cPanel.
5. **Username**: escribe `shop`
6. **Password**: clic en **Generate** (Generar) y **cópiala en un lugar seguro**. La usarás en la Parte C.
7. **Storage space**: elige **1 MB** o el mínimo (no lo vamos a usar como buzón).
8. Clic en **+ Create** (abajo). Listo: existe `shop@juandiego.us`.

## Parte B · En cPanel: reenviar todo a tu Gmail (2 min)

1. En el buscador de cPanel escribe **Forwarders** y ábrelo.
2. Clic en **Add Forwarder** (Agregar reenviador).
3. **Address to Forward**: escribe `shop` y en el menú del dominio elige `juandiego.us`.
4. **Destination** → deja marcado **Forward to Email Address** y escribe **tu Gmail** (el que usas siempre).
5. Clic en **Add Forwarder**.

## Parte C · Ver los datos del servidor de correo (1 min)

1. En cPanel vuelve a **Email Accounts**.
2. En la fila de `shop@juandiego.us`, clic en **Connect Devices** (Conectar dispositivos).
3. Busca el recuadro **Secure SSL/TLS Settings (Recommended)** y anota:
   - **Outgoing Server** (algo como `mail.juandiego.us` o el nombre del servidor) → **SMTP Port** (normalmente **465**).
   - **Username** → es `shop@juandiego.us` completo.

## Parte D · En Gmail: enviar como shop@ (5 min)

1. Abre **Gmail** → rueda ⚙️ arriba a la derecha → **See all settings** (Ver toda la configuración).
2. Pestaña **Accounts and Import** (Cuentas e importación) — si tu Gmail es de empresa se llama **Accounts** (Cuentas).
3. En **Send mail as** (Enviar como) → **Add another email address** (Añadir otra dirección de correo).
4. Se abre una ventanita:
   - **Name**: `Tienda Juan Diego Network`
   - **Email address**: `shop@juandiego.us`
   - Deja marcado **Treat as an alias** (Tratar como alias).
   - Clic en **Next Step**.
5. Pantalla del servidor SMTP (con los datos de la Parte C):
   - **SMTP Server**: el *Outgoing Server* que anotaste.
   - **Port**: `465`
   - **Username**: `shop@juandiego.us`
   - **Password**: la contraseña de la Parte A.
   - Marca **Secured connection using SSL**.
   - Clic en **Add Account**.
6. Gmail manda un **código de verificación** a `shop@juandiego.us`. Gracias al reenviador (Parte B) te llega a tu mismo Gmail en 1–2 minutos (mira también en Spam). Copia el código, pégalo en la ventanita y clic en **Verify**.

## Parte E · Probar (1 min)

1. Desde otro correo (por ejemplo tu celular) manda un correo a `shop@juandiego.us` → debe llegar a tu Gmail.
2. Respóndelo: en el **De / From** elige `Tienda Juan Diego Network <shop@juandiego.us>`.
3. Opcional: en Gmail → ⚙️ → Accounts → «When replying to a message» → **Reply from the same address the message was sent to**. Así respondes como shop@ automáticamente.

## Parte F · En Shopify (2 min)

1. Shopify → **Settings** (abajo a la izquierda) → **Store details**.
2. En **Contact information** clic en el lápiz → **Store email**: `shop@juandiego.us` → **Save**.
3. Te llega a Gmail un correo de Shopify para verificar → clic en **Verify**.

Avísame cuando termines la Parte F y te paso los pasos para «autenticar el dominio» en Shopify
(para que los correos de pedidos no caigan en spam). Esa parte es copiar 4 registros en cPanel → **Zone Editor**.
