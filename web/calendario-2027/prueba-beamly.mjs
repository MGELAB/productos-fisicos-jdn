// Prueba del bloque como lo dejaría Beamly, sobre la página publicada real (MAT-85).
// 1. Pasa dist/beamly-embed.html por GrapesJS (el constructor de páginas de Beamly).
// 2. Aplica lo que el Beamly real hace además (visto en diciembre): vacía los <button> y quita los alt.
// 3. Abre https://juandiegonetwork.com/calendario2027, pone ese bloque en lugar del que hay
//    (sin quitar el CSS viejo que Beamly guarda) y comprueba que se ve bien a 1440 y 390.
//
// Uso: GJS=/ruta/a/node_modules node web/calendario-2027/prueba-beamly.mjs
// Requiere Playwright (preinstalado en las sesiones en la nube) y grapesjs 0.21.x (solo para esta prueba).
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const AQUI = dirname(fileURLToPath(import.meta.url));
const embed = readFileSync(join(AQUI, "dist", "beamly-embed.html"), "utf8");
const gjs = join(process.env.GJS || "node_modules", "grapesjs", "dist", "grapes.min.js");
const URL_PAGINA = process.env.PAGINA || "https://juandiegonetwork.com/calendario2027";
const CAPTURAS = process.env.CAPTURAS || AQUI;
// Con DT_ID se prueba la visita de un ilustrador (Shopify Collabs): ?dt_id=… en la URL de la página.
const DT_ID = process.env.DT_ID || "";
// Con SINJS=1 el script del bloque no corre: así se ve la página mientras Beamly lo arranca (en un
// celular lento, varios segundos). Tiene que verse bien igual, solo con el <style>.
const SINJS = process.env.SINJS === "1";
const URL_PRUEBA = DT_ID ? `${URL_PAGINA}?dt_id=${DT_ID}` : URL_PAGINA;

let fallos = 0;
const ok = (cond, texto, detalle = "") => {
  if (!cond) fallos++;
  console.log(`  ${cond ? "ok   " : "FALLA"} ${texto} ${detalle}`);
};

const nav = await chromium.launch();

const editor = await nav.newPage();
await editor.setContent('<!doctype html><html><body><div id="gjs"></div></body></html>');
await editor.addScriptTag({ path: gjs });
const guardado = await editor.evaluate(async (src) => {
  const ed = grapesjs.init({
    container: "#gjs",
    height: "300px",
    storageManager: false,
    parser: { optionsHtml: { allowScripts: true } },
  });
  ed.setComponents(src);
  await new Promise((r) => setTimeout(r, 800));
  return { html: ed.getHtml(), css: ed.getCss() };
}, embed);
await editor.close();

const corte = guardado.html.indexOf("<script>");
ok(corte > 0, "el editor conserva el script");
const htmlBeamly =
  guardado.html
    .slice(0, corte)
    .replace(/<button([^>]*)>[\s\S]*?<\/button>/g, "<button$1></button>")
    .replace(/ alt="[^"]*"/g, "") + guardado.html.slice(corte);
const raizId = embed.match(/id="(cg[0-9a-f]{6})"/)[1];

for (const [ancho, alto] of [
  [1440, 900],
  [390, 844],
]) {
  const p = await nav.newPage({ viewport: { width: ancho, height: alto } });
  const errores = [];
  p.on("pageerror", (e) => errores.push(e.message));
  await p.goto(URL_PRUEBA, { waitUntil: "networkidle", timeout: 60000 });
  const puesto = await p.evaluate(
    ({ css, html, sinJs }) => {
      const viejo = document.querySelector(".jdn-cal, [id^='cg'][data-cg-modo]");
      if (!viejo) return false;
      const caja = document.createElement("div");
      caja.innerHTML = `<style>${css}</style>${html}`;
      // innerHTML no ejecuta scripts: se recrean para que corran como en la página publicada.
      for (const s of caja.querySelectorAll("script")) {
        if (sinJs) {
          s.remove();
          continue;
        }
        const n = document.createElement("script");
        n.textContent = s.textContent;
        s.replaceWith(n);
      }
      viejo.replaceWith(caja);
      return true;
    },
    { css: guardado.css, html: htmlBeamly, sinJs: SINJS },
  );
  ok(puesto, `${ancho}: el bloque se pone en la página real`);
  await p.waitForTimeout(2500);
  const r = await p.evaluate((id) => {
    const raiz = document.getElementById(id);
    const cs = (sel, prop) => {
      const e = raiz.querySelector(sel);
      return e ? getComputedStyle(e).getPropertyValue(prop) : "(no existe)";
    };
    const botones = [...raiz.querySelectorAll('button, [role="button"]')].map((b) => b.textContent.trim());
    const imgs = [...raiz.querySelectorAll("img")];
    const rect = raiz.getBoundingClientRect();
    return {
      init: raiz.getAttribute("data-cg-init"),
      heroFondo: cs(".cg-hero", "background-image"),
      tituloColor: cs(".cg-h1", "color"),
      tituloFuente: cs(".cg-h1", "font-family"),
      tituloTam: cs(".cg-h1", "font-size"),
      botonOro: cs(".cg-btn-oro", "background-image"),
      compraFondo: cs(".cg-compra", "background-color"),
      botones,
      sinAlt: imgs.filter((i) => !i.getAttribute("alt")).length,
      izquierda: Math.round(rect.left),
      ancho: Math.round(rect.width),
      vista: document.documentElement.clientWidth,
      scrollX: document.documentElement.scrollWidth > document.documentElement.clientWidth,
      enlace: raiz.querySelector("[data-cg-comprar]").href,
      cantidadVisible: getComputedStyle(raiz.querySelector(".cg-cant")).display !== "none",
      artes: [...raiz.querySelectorAll(".cg-arte")].map((a) => getComputedStyle(a).backgroundImage),
      imgsEnGaleria: raiz.querySelectorAll(".cg-mes img").length,
    };
  }, raizId);
  if (!SINJS) ok(r.init === "1", `${ancho}: el script arranca tras el editor`);
  ok(r.heroFondo.includes("gradient"), `${ancho}: el hero tiene su fondo`, r.heroFondo.slice(0, 40));
  ok(r.tituloColor === "rgb(255, 255, 255)", `${ancho}: el título del hero es blanco`, r.tituloColor);
  ok(r.tituloFuente.includes("Alegreya"), `${ancho}: títulos con la fuente de la marca`, r.tituloFuente);
  ok(r.botonOro.includes("gradient"), `${ancho}: los botones de compra tienen su color`);
  ok(r.compraFondo === "rgb(13, 79, 75)", `${ancho}: la sección de compra tiene fondo verde`, r.compraFondo);
  ok(
    r.botones.length === 3 && r.botones.every((t) => t),
    `${ancho}: los botones conservan su texto aunque Beamly los vacíe`,
    JSON.stringify(r.botones),
  );
  ok(
    r.artes.length === 13 && r.artes.every((b) => b.includes(ancho > 900 ? "-540.jpg" : "-360.jpg")),
    `${ancho}: las 13 ilustraciones tienen su imagen de fondo`,
    `(${r.artes.filter((b) => b.includes(".jpg")).length} de ${r.artes.length})`,
  );
  ok(r.imgsEnGaleria === 0, `${ancho}: la galería no tiene <img> que se pueda guardar`);
  if (!SINJS) ok(r.sinAlt === 0, `${ancho}: todas las imágenes recuperan su alt`, `(${r.sinAlt} sin alt)`);
  ok(
    Math.abs(r.izquierda) <= 1 && Math.abs(r.ancho - r.vista) <= 16,
    `${ancho}: ocupa todo el ancho`,
    `(izq ${r.izquierda}, ancho ${r.ancho} de ${r.vista})`,
  );
  ok(!r.scrollX, `${ancho}: sin scroll horizontal`);
  if (SINJS) {
    ok(r.enlace.includes("/cart/68650386718949:1"), `${ancho}: sin script el botón ya va al checkout`);
  } else if (DT_ID) {
    ok(
      r.enlace.startsWith(`https://81nvqe-w1.myshopify.com/products/calendario-guadalupano-2027?dt_id=${DT_ID}&`),
      `${ancho}: con dt_id el botón va a la página del producto con el código del ilustrador`,
      r.enlace,
    );
    ok(!r.cantidadVisible, `${ancho}: con dt_id se oculta el selector de cantidad`);
  } else {
    ok(r.enlace.includes("/cart/68650386718949:1"), `${ancho}: el botón va al checkout`);
    ok(r.cantidadVisible, `${ancho}: sin dt_id se ve el selector de cantidad`);
  }
  // Salto interno: el botón «Ver las ilustraciones» baja a la galería sin cambiar de página.
  const antes = p.url();
  if (SINJS) {
    ok(errores.length === 0, `${ancho}: sin errores de JavaScript`, errores.join(" | "));
    await p.screenshot({ path: join(CAPTURAS, `beamly-${ancho}-sinjs.png`), fullPage: false });
    await p.close();
    continue;
  }
  await p.click(`#${raizId} [data-cg-ir]`);
  await p.waitForTimeout(1200);
  ok(p.url() === antes, `${ancho}: «Ver las ilustraciones» no cambia de página`);
  ok(errores.length === 0, `${ancho}: sin errores de JavaScript`, errores.join(" | "));
  await p.evaluate(() => window.scrollTo(0, 0));
  await p.waitForTimeout(500);
  // Las imágenes con loading="lazy" solo cargan al acercarse: se recorre la página antes de capturar.
  await p.evaluate(async () => {
    for (let y = 0; y < document.body.scrollHeight; y += 600) {
      window.scrollTo(0, y);
      await new Promise((r) => setTimeout(r, 120));
    }
    window.scrollTo(0, 0);
  });
  await p.waitForTimeout(800);
  await p.screenshot({ path: join(CAPTURAS, `beamly-${ancho}${DT_ID ? "-afiliado" : ""}.png`), fullPage: true });
  await p.close();
}

await nav.close();
console.log(fallos ? `\n${fallos} comprobaciones fallaron.` : "\nTodo bien.");
process.exit(fallos ? 1 : 0);
