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

> **Corrección (5 dic 2026):** ya no existe el «token permanente» (`shpat_`)
> que se copiaba desde el admin. Desde el 1 de enero de 2026 no se pueden crear
> apps personalizadas en el admin, y las apps creadas desde el 1 de diciembre
> de 2026 solo reciben tokens que caducan
> ([shopify.dev: access tokens](https://shopify.dev/docs/apps/build/authentication-authorization/access-tokens)).

### Camino recomendado: Shopify CLI en tu computadora

Inicias sesión desde el navegador y el CLI guarda el acceso. Después Claude
Code en tu computadora (o yo, si conectas una carpeta con Remote Control desde
la app de escritorio de Claude) ejecuta las consultas.

1. Instala Node.js 22.12 o superior ([nodejs.org](https://nodejs.org)).
2. Instala el CLI:

```bash
npm install -g @shopify/cli@latest
```

3. Autoriza la tienda (se abre el navegador; entra con tu cuenta de dueño):

```bash
shopify store auth --store TU-TIENDA.myshopify.com --scopes read_products,write_products,read_orders,read_discounts,write_discounts,read_content,write_content,read_online_store_pages,write_online_store_pages
```

4. Prueba que funciona:

```bash
shopify store execute --store TU-TIENDA.myshopify.com --query 'query { shop { name } }'
```

5. Opcional, el plugin oficial para Claude Code:

```bash
claude plugin install shopify-ai-toolkit@claude-plugins-official
```

Notas:
- Los cambios (mutaciones) están desactivados por defecto; hay que añadir
  `--allow-mutations` en cada comando que modifique la tienda.
- El acceso caduca (es un token «online», probablemente 24 h). Si un comando
  falla por autorización, se vuelve a correr el paso 3.
- **Probado el 5 dic 2026 en la tienda real de JDN (`81nvqe-w1.myshopify.com`,
  plan Basic): funciona.**

#### Desde una sesión de Claude Code en la nube (probado)

El CLI corre en la máquina de la nube y Shopify redirige al final a
`http://127.0.0.1:13387/...`, que está en esa máquina, no en la de Mateo:

1. Claude corre `shopify store auth` y pasa el enlace de autorización.
2. Mateo lo abre, autoriza y el navegador muestra «no se puede conectar».
3. Mateo copia la dirección completa de la barra (`http://127.0.0.1:13387/auth/callback?code=...`)
   y la pega en el chat.
4. Claude la entrega al CLI con `curl` dentro de la máquina y queda autorizado.

El código es de un solo uso, caduca en minutos y no sirve sin la clave PKCE
que solo existe en la máquina del CLI. El acceso se pierde cuando la máquina
en la nube se recicla o cuando caduca el token: entonces se repite.
- Docs: [store auth](https://shopify.dev/docs/api/shopify-cli/store/store-auth) ·
  [store execute](https://shopify.dev/docs/api/shopify-cli/store/store-execute).
- Telemetría del plugin: para desactivarla,
  `mkdir -p ~/.config/shopify-ai-toolkit && touch ~/.config/shopify-ai-toolkit/opt-out`.

### Camino para sesiones en la nube (más complicado, no recomendado ahora)

App creada en el [Dev Dashboard](https://dev.shopify.com/dashboard/) con
*client credentials*: da un token de 24 h que hay que pedir cada día con el
Client ID y el Client secret. Solo funciona si la tienda pertenece a la misma
organización del Dev Dashboard; una tienda creada desde el admin normalmente no
lo está y da el error `shop_not_permitted`.

### ¿Hace falta de verdad?

Para el calendario, casi todo en Shopify se hace desde la interfaz: Printful
crea el producto en la tienda, el Buy Button se genera en dos clics y las
políticas salen de plantillas. El acceso por CLI sirve para ahorrar trabajo
repetitivo: descripciones, muchos códigos de descuento para afiliados, reportes.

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
app, crear en lote los códigos de descuento por persona con el acceso de Shopify CLI.

---

## Qué necesito de ti mañana para avanzar solo

1. Aprobación del costo de Shopify en el chat (MAT-82).
2. Crear la cuenta de Shopify y pasarme el dominio `xxxx.myshopify.com`.
3. Si quieres que trabaje directo en Shopify: instalar Shopify CLI y autorizar la tienda (ver «Camino recomendado»).
4. Crear el token de Printful y pegarlo cuando abra el formulario.
5. Las imágenes o el tema del calendario.

Con eso dejo listos productos, descripciones, políticas, precios y el bloque
de código para Beamly; tú solo pegas el bloque y pruebas una compra.
