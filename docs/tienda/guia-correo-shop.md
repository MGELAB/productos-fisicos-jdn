# Guía clic por clic: correo shop@juandiego.us (MAT-87)

Objetivo: que `shop@juandiego.us` llegue a tu buzón y que Shopify mande los correos de pedidos desde esa dirección.

El correo de `juandiego.us` vive en el mismo servidor que el dominio (su registro MX apunta a `juandiego.us`), así que casi seguro se administra desde **cPanel**, como el DNS de juandiegonetwork.com.
Si cuando hiciste `recetashildegarda@juandiego.us` usaste otro panel, dime cuál y ajusto los pasos.

## Parte 1 · Crear el alias (5 min)

1. Entra al cPanel de **juandiego.us**. Suele estar en `https://juandiego.us/cpanel` o en el panel de tu proveedor de hosting.
2. Busca la sección **Email** (Correo electrónico).
3. Haz clic en **Forwarders** (Reenviadores).
4. Haz clic en el botón **Add Forwarder** (Agregar reenviador).
5. En **Address to Forward** (Dirección que se reenvía) escribe: `shop`
   - A la derecha debe decir `@juandiego.us`. Si hay un menú de dominios, elige `juandiego.us`.
6. En **Destination** (Destino) deja marcado **Forward to Email Address** y escribe el correo donde quieres recibirlos (tu correo de siempre).
7. Clic en **Add Forwarder**.
8. **Prueba:** desde otro correo manda un mensaje a `shop@juandiego.us`. Debe llegarte en 1–2 minutos (revisa spam).

> ¿Quieres poder **responder** como shop@juandiego.us desde Gmail? Entonces en vez de *Forwarders* usa **Email Accounts → Create**, crea `shop` con contraseña, y después en Gmail: *Configuración → Cuentas → Enviar como → Añadir otra dirección*. Para la tienda basta con el reenviador.

## Parte 2 · Ponerlo en Shopify (5 min)

1. En el admin de Shopify: **Settings** (Configuración, abajo a la izquierda).
2. **Store details** (Detalles de la tienda) → en **Contact information** haz clic en el lápiz.
3. Cambia **Store email** a `shop@juandiego.us` → **Save**.
4. Shopify manda un correo de verificación a `shop@juandiego.us`. Te llegará por el reenviador: ábrelo y haz clic en **Verify**.
5. En el mismo lugar, si aparece **Sender email** (Correo del remitente), pon también `shop@juandiego.us`.

## Parte 3 · Autenticar el dominio (para que no llegue a spam) (10 min)

1. Shopify → **Settings → Notifications**.
2. Arriba verás un aviso tipo *«Authenticate your domain»* junto a `shop@juandiego.us`. Clic en **Authenticate** (Autenticar).
3. Shopify te muestra **4 registros CNAME** (tipo, nombre y valor). Deja esa pestaña abierta.
4. En otra pestaña, en el cPanel de juandiego.us: sección **Domains** → **Zone Editor** (Editor de zona).
5. En la fila de `juandiego.us` clic en **Manage** (Administrar).
6. Para **cada** registro que te dio Shopify:
   1. Clic en **+ Add Record** → elige **Add CNAME Record**.
   2. **Name:** copia el nombre que te dio Shopify (cPanel le agrega `.juandiego.us` al final; si Shopify ya lo trae completo, también vale).
   3. **CNAME / Record:** copia el valor que te dio Shopify.
   4. Clic en **Save Record**.
7. Vuelve a Shopify y clic en **Verify** (Verificar). Puede tardar desde minutos hasta 48 h. Si dice que falta, espera y vuelve a darle.

Cuando termines, avísame y reviso desde aquí que la tienda ya use `shop@juandiego.us`.
