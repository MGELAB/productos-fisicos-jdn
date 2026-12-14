// Comportamiento de la landing dentro de Beamly. Lo que se aprendió en la landing de diciembre
// (repo MGELAB/diciembre, ADR 0002) y se aplica aquí:
// - El CSS viaja en este script y se inyecta al arrancar (el editor de Beamly reescribe <style>).
// - Beamly vacía los <button> y quita los alt: el texto va en data-cg-b y el alt en data-cg-alt.
// - El sitio usa <base href="/">: los saltos internos son botones con scrollIntoView.
// - Beamly es Angular con SSR: el arranque es idempotente y se desmonta si la raíz desaparece.
(() => {
  const ID = "__ROOT__";
  const CSS = "__CSS__";
  const TIENDA = "https://81nvqe-w1.myshopify.com";
  const VARIANTE = "68650386718949";
  const PRODUCTO = "calendario-guadalupano-2027";
  const PRECIO = 27;
  const MAX = 10;
  const FUENTES =
    "https://fonts.googleapis.com/css2?family=Alegreya:ital,wght@0,400;0,700;1,400;1,700&family=Montserrat:wght@400;500;600;700&display=swap";

  function iniciar(raiz) {
    raiz.setAttribute("data-cg-init", "1");
    if (!raiz.querySelector("style[data-cg-css]")) {
      const hoja = document.createElement("style");
      hoja.setAttribute("data-cg-css", "");
      hoja.textContent = CSS;
      raiz.insertBefore(hoja, raiz.firstChild);
    }

    for (const b of raiz.querySelectorAll("button[data-cg-b]")) {
      if (!b.textContent.trim()) b.textContent = decodeURIComponent(b.getAttribute("data-cg-b"));
    }
    // Refuerzo de la protección del CSS: sin menú contextual ni arrastre sobre las ilustraciones.
    const sinMenu = (e) => {
      if (e.target.closest && e.target.closest(".cg-mes, .cg-hero-img, .cg-mocks")) e.preventDefault();
    };
    raiz.addEventListener("contextmenu", sinMenu);
    raiz.addEventListener("dragstart", sinMenu);
    // Si jsDelivr no responde, la ilustración se pide a GitHub.
    for (const i of raiz.querySelectorAll("img[data-cg-respaldo]")) {
      const cambiar = () => {
        const r = i.getAttribute("data-cg-respaldo");
        if (r && i.src !== r) {
          i.removeAttribute("srcset");
          i.src = r;
        }
      };
      if (i.complete && i.naturalWidth === 0 && i.currentSrc) cambiar();
      else i.addEventListener("error", cambiar, { once: true });
    }
    for (const i of raiz.querySelectorAll("img[data-cg-alt]")) {
      if (!i.getAttribute("alt")) i.setAttribute("alt", i.getAttribute("data-cg-alt"));
    }

    // Fuentes de la marca: el sitio ya carga Alegreya y Montserrat; si faltan, se piden una vez.
    if (document.fonts && !document.querySelector("link[data-cg-fuentes]")) {
      let alegreya = false;
      let montserrat = false;
      document.fonts.forEach((c) => {
        const f = c.family.replace(/["']/g, "");
        if (f === "Alegreya") alegreya = true;
        if (f === "Montserrat") montserrat = true;
      });
      if (!alegreya || !montserrat) {
        const l = document.createElement("link");
        l.rel = "stylesheet";
        l.href = FUENTES;
        l.setAttribute("data-cg-fuentes", "");
        document.head.appendChild(l);
      }
    }

    const limpiezas = [];
    const escuchar = (el, tipo, fn, op) => {
      el.addEventListener(tipo, fn, op);
      limpiezas.push(() => el.removeEventListener(tipo, fn, op));
    };

    // Ancho completo aunque el contenedor de Beamly sea más angosto, sin scroll horizontal.
    function ajustarAncho() {
      const ancho = document.documentElement.clientWidth;
      raiz.style.width = `${ancho}px`;
      raiz.style.maxWidth = `${ancho}px`;
      raiz.style.marginLeft = "0px";
      const izquierda = raiz.getBoundingClientRect().left;
      raiz.style.marginLeft = `${-izquierda}px`;
    }
    ajustarAncho();
    let temporizador = 0;
    escuchar(window, "resize", () => {
      clearTimeout(temporizador);
      temporizador = setTimeout(ajustarAncho, 120);
    });

    // Código de afiliado o descuento: ?codigo=XXXX (o ?discount=) en la URL de la página.
    const params = new URLSearchParams(window.location.search);
    const codigo = (params.get("codigo") || params.get("discount") || "").replace(/[^A-Za-z0-9_-]/g, "");
    // Ilustradores (Shopify Collabs): su enlace trae ?dt_id=. Collabs solo acredita la venta si el
    // comprador pasa por la tienda con ese parámetro, así que esas visitas van a la página del
    // calendario en Shopify (igual que el enlace oficial del ilustrador) y no directo al pago.
    const dtId = (params.get("dt_id") || "").replace(/[^A-Za-z0-9_-]/g, "");
    if (dtId) {
      raiz.setAttribute("data-cg-afiliado", "");
      const pagar = raiz.querySelector(".cg-caja [data-cg-comprar]");
      if (pagar) pagar.textContent = "Comprar →";
    }
    let cantidad = 1;
    const enlace = () => {
      if (dtId) {
        const q = [
          `dt_id=${encodeURIComponent(dtId)}`,
          "utm_source=affiliate",
          "utm_medium=landing",
          "utm_campaign=calendario-2027",
        ];
        return `${TIENDA}/products/${PRODUCTO}?${q.join("&")}`;
      }
      const q = ["utm_source=juandiegonetwork", "utm_medium=landing", "utm_campaign=calendario-2027"];
      if (codigo) q.unshift(`discount=${encodeURIComponent(codigo)}`);
      return `${TIENDA}/cart/${VARIANTE}:${cantidad}?${q.join("&")}`;
    };
    const pintar = () => {
      for (const a of raiz.querySelectorAll("[data-cg-comprar]")) a.href = enlace();
      const c = raiz.querySelector("[data-cg-cantidad]");
      if (c) c.textContent = String(cantidad);
      const s = raiz.querySelector("[data-cg-subtotal]");
      if (s) s.textContent = `${PRECIO * cantidad} USD`;
    };
    pintar();

    // Los botones son <span role="button"> (Beamly vacía los <button> al guardar): Enter y espacio
    // también los activan.
    escuchar(raiz, "keydown", (e) => {
      const t = e.target instanceof Element ? e.target : null;
      if (t?.getAttribute("role") === "button" && (e.key === "Enter" || e.key === " ")) {
        e.preventDefault();
        t.click();
      }
    });

    escuchar(raiz, "click", (e) => {
      const t = e.target instanceof Element ? e.target : null;
      if (!t) return;
      const ir = t.closest("[data-cg-ir]");
      if (ir) {
        const destino = raiz.querySelector(`#${ir.getAttribute("data-cg-ir")}`);
        if (destino) destino.scrollIntoView({ behavior: "smooth", block: "start" });
        return;
      }
      if (t.closest("[data-cg-menos]")) {
        cantidad = Math.max(1, cantidad - 1);
        pintar();
      } else if (t.closest("[data-cg-mas]")) {
        cantidad = Math.min(MAX, cantidad + 1);
        pintar();
      }
    });

    // Barra de compra en móvil: aparece al pasar el hero y se esconde en la sección de compra.
    const barra = raiz.querySelector("[data-cg-barra]");
    const hero = raiz.querySelector(".cg-hero");
    const compra = raiz.querySelector("#cg-comprar");
    if (barra && hero && "IntersectionObserver" in window) {
      let heroVisible = true;
      let compraVisible = false;
      const actualizar = () => barra.classList.toggle("cg-ver", !heroVisible && !compraVisible);
      const o1 = new IntersectionObserver((e) => {
        heroVisible = e[0].isIntersecting;
        actualizar();
      });
      o1.observe(hero);
      limpiezas.push(() => o1.disconnect());
      if (compra) {
        const o2 = new IntersectionObserver((e) => {
          compraVisible = e[0].isIntersecting;
          actualizar();
        });
        o2.observe(compra);
        limpiezas.push(() => o2.disconnect());
      }
    }

    // Autodesmontaje: si el router de Beamly quita la raíz, se limpia todo y se vuelve a buscar.
    const vigia = setInterval(() => {
      if (raiz.isConnected) return;
      clearInterval(vigia);
      for (const f of limpiezas) {
        try {
          f();
        } catch (_e) {
          // Seguir limpiando aunque una limpieza falle.
        }
      }
      arrancar();
    }, 700);
  }

  // Arranque idempotente: el script puede correr antes o después del HTML, una o dos veces.
  function arrancar() {
    let espera = 250;
    let total = 0;
    const probar = () => {
      const r = document.getElementById(ID);
      if (!r) return false;
      if (!r.hasAttribute("data-cg-init")) iniciar(r);
      return true;
    };
    const otraVez = () => {
      if (probar() || total > 60000) return;
      total += espera;
      setTimeout(otraVez, espera);
      espera = Math.min(espera * 1.5, 5000);
    };
    if (!probar()) otraVez();
  }

  arrancar();
})();
