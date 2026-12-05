# Cómo conectar a Claude con Printful, Shopify y Beamly

Issue: MAT-81. Investigado el 5 de diciembre de 2026.

Respuesta corta: **Shopify y Printful sí se pueden conectar** para que Claude
haga la mayor parte del trabajo. **Beamly no** tiene API ni MCP: ahí Claude solo
puede preparar el código que tú pegas (o hacerlo con Claude en Chrome).

En el directorio de conectores de claude.ai no encontré conectores de Shopify
ni de Printful, así que las rutas son las de abajo.

## Regla para todas las claves

- **Nunca pegues una clave en el chat.** En una sesión de Claude Code en la
  nube, cuando haga falta, yo abro el formulario seguro de credenciales
  (`request_credential`): tú pegas la clave ahí, se guarda en el entorno y el
  proxy la inyecta en las peticiones. Yo nunca veo el valor.
- En tu computadora, las claves van en variables de entorno o en `.env`
  (ya está en `.gitignore`). Nunca en el repo.

---

## Shopify

Dos caminos. Elige uno.

### Camino A (recomendado para sesiones en la nube): app personalizada con token de Admin API

Sirve para que yo, desde una sesión como esta, gestione productos,
descripciones, políticas, códigos de descuento (afiliados sin app) y lea pedidos.

1. En el admin de Shopify: *Settings → Apps and sales channels → Develop apps*
   (en tiendas nuevas puede llevarte al *Dev Dashboard*). Crea una app llamada
   «Claude JDN».
2. Permisos (Admin API scopes), solo los necesarios:
   `read_products, write_products, read_orders, read_discounts, write_discounts,
   read_price_rules, write_price_rules, read_online_store_pages, write_online_store_pages,
   read_content, write_content`.
3. Instala la app en la tienda y copia el **Admin API access token**
   (empieza por `shpat_`). Solo se muestra una vez.
4. Dime el dominio `xxxx.myshopify.com`. Yo abro el formulario seguro para el
   host `xxxx.myshopify.com`, cabecera `X-Shopify-Access-Token`, y lo pegas ahí.

Costo: 0 USD (las apps personalizadas no cobran).

### Camino B (en tu computadora): Shopify AI Toolkit para Claude Code

Es el camino oficial de Shopify. Útil si trabajas con Claude Code en tu Mac.

```bash
claude plugin install shopify-ai-toolkit@claude-plugins-official
```

Incluye documentación y validación de la API, y ejecuta tareas en la tienda a
través del contexto autenticado de Shopify CLI (Node 18+). Tú inicias sesión en
la tienda desde el navegador cuando el CLI lo pida. Notas:

- Hay reportes de que el CLI limita las mutaciones en tiendas que no son de
  desarrollo o pide confirmación. Revisa la documentación vigente:
  [shopify.dev/docs/apps/build/ai-toolkit](https://shopify.dev/docs/apps/build/ai-toolkit).
- La telemetría viene activada. Para desactivarla:

```bash
mkdir -p ~/.config/shopify-ai-toolkit && touch ~/.config/shopify-ai-toolkit/opt-out
```

---

## Printful

Printful no tiene MCP oficial. Hay servidores MCP de terceros (por ejemplo
Purple-Horizons/printful-mcp, Composio, AnythingMCP), pero no hacen falta:
con un token y la API REST yo puedo trabajar directo, sin instalar nada.

1. Entra a [developers.printful.com/tokens](https://developers.printful.com/tokens)
   con tu cuenta de Printful.
2. Crea un **private token**: acceso solo a la tienda de JDN, con fecha de
   caducidad (no se renueva; hay que crear otro al vencer).
3. Yo abro el formulario seguro para el host `api.printful.com` (Bearer token).

Con eso puedo: consultar costos y envíos, generar mockups, revisar productos
sincronizados y el estado de los pedidos, y avisarte de pedidos con problemas.

Lo que **no** conviene hacer por API: crear el producto del calendario en una
tienda conectada a Shopify. Hay reportes de que Printful no lo permite en
tiendas sincronizadas; se hace en 5 minutos desde el panel de Printful (paso 3
de la guía).

---

## Beamly (juandiegonetwork.com)

- No encontré API pública ni MCP.
- Su widget «Embed Code» acepta HTML, CSS y JavaScript; el JavaScript solo se
  ejecuta en la página publicada, no en el editor.
- Opciones:
  1. Yo preparo el bloque de código y tú lo pegas (como en MAT-78).
  2. Si usas Claude en Chrome, puedo hacerlo yo en tu navegador con tu sesión
     de Beamly, pidiéndote confirmación antes de publicar.

---

## Shopify Collabs (afiliados, fase 2)

No tiene API pública. El programa lo creas tú desde la app. Yo puedo escribir
las invitaciones, las condiciones del programa y, si usas la alternativa sin
app, crear en lote los códigos de descuento por persona con el token del Camino A.

---

## Qué necesito de ti mañana para avanzar solo

1. Aprobación del costo de Shopify en el chat (MAT-82).
2. Crear la cuenta de Shopify y pasarme el dominio `xxxx.myshopify.com`.
3. Crear la app personalizada (Camino A) y pegar el token cuando abra el formulario.
4. Crear el token de Printful y pegarlo cuando abra el formulario.
5. Las imágenes o el tema del calendario.

Con eso dejo listos productos, descripciones, políticas, precios y el bloque
de código para Beamly; tú solo pegas el bloque y pruebas una compra.
