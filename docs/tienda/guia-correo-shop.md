# Guía clic por clic: correo shop@juandiego.us (MAT-87)

Decisión de Mateo (7 dic 2026): `shop@juandiego.us` va como **alias en su cuenta de Google**
(Google Workspace), no como reenviador de cPanel.

> ⚠️ **Antes de empezar, una comprobación.** Hoy el registro MX de `juandiego.us` apunta a
> `juandiego.us` (servidor de hosting con DNS en serverhostgroup.com), **no a Google**.
> Con el MX así, un correo enviado a `shop@juandiego.us` lo recibe ese servidor y **no llega a Gmail**,
> aunque el alias exista en Google. El paso 1 sirve para saber si es un problema.

## Paso 1 · ¿juandiego.us está en tu Google Workspace?

1. Entra a **admin.google.com** con tu cuenta de administrador.
2. Menú ☰ → **Account** (Cuenta) → **Domains** (Dominios) → **Manage domains** (Administrar dominios).
3. Busca `juandiego.us` en la lista:
   - **Aparece como «Secondary domain» o «User alias domain» y verificado** → sigue con el paso 2.
   - **No aparece** → hay que añadirlo («Add a domain»). Google pide verificarlo y cambiar el MX,
     y eso movería **todo** el correo de juandiego.us a Google (incluido recetashildegarda@). Avísame antes de hacerlo.

## Paso 2 · Crear el alias

1. En admin.google.com: menú ☰ → **Directory** (Directorio) → **Users** (Usuarios).
2. Haz clic en **tu nombre**.
3. Abre la sección **User information** (Información del usuario).
4. En **Alternate email addresses (email aliases)** (Direcciones de correo alternativas) haz clic en **Add an alternate email** (Añadir).
5. Escribe `shop` y en el menú de la derecha elige `@juandiego.us`.
6. **Save** (Guardar). Puede tardar unos minutos (a veces hasta 24 h).

## Paso 3 · Probar que llega

1. Desde otro correo (no el tuyo), manda un mensaje a `shop@juandiego.us`.
2. Si te llega a Gmail en unos minutos: listo. Si no llega o rebota, es el MX (ver aviso de arriba): dime y lo resolvemos.

## Paso 4 · Poder responder como shop@ (opcional pero recomendado)

1. En **Gmail** → ⚙️ → **See all settings** (Ver toda la configuración) → pestaña **Accounts** (Cuentas).
2. En **Send mail as** (Enviar como) → **Add another email address** (Añadir otra dirección).
3. Nombre: `Tienda Juan Diego Network` · Correo: `shop@juandiego.us` · deja marcado «Treat as an alias».
4. **Next Step** → como es alias de Workspace, normalmente se agrega sin más. Si pide verificación, abre el correo que llega y confirma.

## Paso 5 · Ponerlo en Shopify

1. Shopify → **Settings** → **Store details** → lápiz en **Contact information**.
2. **Store email**: `shop@juandiego.us` → **Save**.
3. Llega un correo de verificación a `shop@juandiego.us` (por el alias, a tu Gmail): clic en **Verify**.
4. Si aparece **Sender email**, pon también `shop@juandiego.us`.

## Paso 6 · Autenticar el dominio en Shopify (para no caer en spam)

1. Shopify → **Settings → Notifications** → aviso «Authenticate your domain» → **Authenticate**.
2. Shopify muestra **4 registros CNAME**. Se añaden en el DNS de juandiego.us, que hoy vive en el
   hosting (serverhostgroup.com → cPanel → **Domains → Zone Editor → Manage → Add Record → CNAME**).
3. Vuelve a Shopify → **Verify**. Puede tardar hasta 48 h.

Cuando termines, avísame y reviso desde aquí que la tienda use `shop@juandiego.us`.
