"""Coloca cada ilustración a página completa: cubre exactamente la línea de corte.

Las ilustraciones miden 11 × 17 in a 300 DPI (3300 × 5100 px): son la página entera. Se escalan
de forma uniforme (≈1.0016) para cubrir el corte, centradas, sin recortar nada de lo que queda
dentro del corte ni alterar sus píxeles. El sangrado de fuera del corte, que elimina la
guillotina, se rellena reflejando en espejo los bordes de la propia ilustración, sin desenfoque.
Las casi cuadradas (que no llegan al alto del corte) van arriba a todo el ancho del corte y,
debajo, se continúa el color de su borde inferior: esa zona queda tras el panel de la cuadrícula.
Bajo el panel asoma una franja de la ilustración hasta el corte (ver `franja_bajo_panel`).

`inicio_arte` y `fin_arte` (scripts/arte-2027.json) marcan dónde empieza y dónde termina el arte
esencial. Si el panel de la cuadrícula taparía el final, la ilustración puede subir (misma escala)
hasta dejar `inicio_arte` a un respiro del corte: arriba solo se pierde fondo, y lo que queda sin
arte abajo (tras el panel y en sus bordes) se rellena en espejo del borde inferior.

Si el artista pintó un velo para la cuadrícula (`velo`), el panel lo tapa entero (ver calendario.py).

Si la firma del artista queda bajo el panel, `firma` la copia (solo el trazo, como capa con
transparencia) a otra zona del fondo que sí queda a la vista (ver `aplicar_firma`); con
`borrar_origen`, además la borra de su sitio (ver `borrar_firma`).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat


@dataclass(frozen=True)
class Firma:
    """Firma del artista que se copia a una zona visible: px del original (antes de escalarlo)."""

    origen: tuple[int, int, int, int]  # caja de la firma en el original (con algo de fondo alrededor)
    destino: tuple[int, int]  # esquina superior izquierda donde va la caja `origen` ya escalada
    escala: float = 1.0
    # Color RGB del trazo copiado; None: el del trazo original. Sirve para aclararlo cuando el
    # fondo de destino es más oscuro que el papel de origen (septiembre: trazo crema sobre cielo).
    color: tuple[int, int, int] | None = None
    # Borra el trazo original de su sitio (septiembre: asomaba partido bajo el panel, duplicado).
    borrar_origen: bool = False

    def __post_init__(self) -> None:
        x0, y0, x1, y1 = self.origen
        if x1 <= x0 or y1 <= y0 or min(self.origen) < 0:
            raise ValueError(f"firma: caja de origen no válida {self.origen}")
        if not 0.5 <= self.escala <= 1.5:
            raise ValueError(f"firma: escala {self.escala} fuera de 0.5–1.5")
        if self.color is not None and (len(self.color) != 3 or not all(0 <= c <= 255 for c in self.color)):
            raise ValueError(f"firma: color no válido {self.color}")


@dataclass(frozen=True)
class Arte:
    archivo: str
    fin_arte: float
    inicio_arte: float = 0.0  # dónde empieza el arte esencial; lo de arriba es fondo que puede perderse
    recorte: tuple[int, int, int, int] = (0, 0, 0, 0)  # sangrado propio del original: izq, arriba, der, abajo
    tamano: tuple[int, int] | None = None  # tamaño del original, para comprobarlo y para los tests
    mes: int | None = None
    bajo_panel: str = ""  # qué arte (no fondo) queda bajo el panel aunque se respete fin_arte, o por qué
    notas: str = ""
    firma: Firma | None = None  # firma que queda bajo el panel y se repite en una zona visible
    # Velo que el propio artista pintó abajo para alojar la cuadrícula (fracción del alto útil donde
    # empieza): el panel lo tapa entero, de lado a lado, empezando justo sobre su borde.
    velo: float | None = None
    holgura: int | None = None  # px mínimos entre fin_arte y el panel, si no vale el general
    # Aire mínimo sobre inicio_arte al subir (fracción del alto del corte), si no vale el general;
    # negativo: se acepta perder ese tanto del borde de inicio_arte (p. ej., el extremo de un halo).
    respiro: float | None = None

    def __post_init__(self) -> None:
        if not 0 < self.fin_arte <= 1:
            raise ValueError(f"{self.archivo}: fin_arte debe estar entre 0 y 1")
        if not 0 <= self.inicio_arte < self.fin_arte:
            raise ValueError(f"{self.archivo}: inicio_arte debe estar entre 0 y fin_arte")
        if any(r < 0 for r in self.recorte):
            raise ValueError(f"{self.archivo}: recorte negativo")
        if self.velo is not None and not 0 < self.velo < 1:
            raise ValueError(f"{self.archivo}: velo debe estar entre 0 y 1")
        if self.holgura is not None and self.holgura < 0:
            raise ValueError(f"{self.archivo}: holgura negativa")
        if self.respiro is not None and not -0.01 <= self.respiro <= 0.05:
            raise ValueError(f"{self.archivo}: respiro fuera de −0.01–0.05")

    @property
    def tamano_util(self) -> tuple[int, int] | None:
        """Tamaño sin el sangrado propio del original: lo que debe cubrir el corte."""
        if self.tamano is None:
            return None
        izq, arriba, der, abajo = self.recorte
        return self.tamano[0] - izq - der, self.tamano[1] - arriba - abajo


ARTE_POR_DEFECTO = Arte(archivo="", fin_arte=1.0, notas="sin configurar: se asume que todo es arte esencial")


def cargar_artes(archivo: Path) -> dict[str, Arte]:
    """Lee scripts/arte-2027.json: {"ilustraciones": [{"archivo": …, "fin_arte": …}, …]}."""
    datos = json.loads(archivo.read_text(encoding="utf-8"))
    artes: dict[str, Arte] = {}
    for e in datos["ilustraciones"]:
        a = Arte(
            archivo=e["archivo"],
            fin_arte=e["fin_arte"],
            inicio_arte=e.get("inicio_arte", 0.0),
            recorte=tuple(e.get("recorte", (0, 0, 0, 0))),
            tamano=tuple(e["tamano"]) if e.get("tamano") else None,
            mes=e.get("mes"),
            bajo_panel=e.get("bajo_panel", ""),
            notas=e.get("notas", ""),
            firma=_leer_firma(e["firma"]) if e.get("firma") else None,
            velo=e.get("velo"),
            holgura=e.get("holgura"),
            respiro=e.get("respiro"),
        )
        if a.archivo in artes:
            raise ValueError(f"ilustración repetida en {archivo}: {a.archivo}")
        artes[a.archivo] = a
    meses = [a.mes for a in artes.values() if a.mes]
    if len(meses) != len(set(meses)):
        raise ValueError(f"dos ilustraciones con el mismo mes en {archivo}")
    return artes


def _leer_firma(e: dict) -> Firma:
    color = tuple(e["color"]) if e.get("color") else None
    return Firma(
        origen=tuple(e["origen"]),
        destino=tuple(e["destino"]),
        escala=e.get("escala", 1.0),
        color=color,
        borrar_origen=e.get("borrar_origen", False),
    )


# ---------------------------------------------------------------- firma


def capa_firma(
    img: Image.Image, origen: tuple[int, int, int, int], color: tuple[int, int, int] | None = None
) -> Image.Image:
    """Trazo oscuro de la caja `origen` como capa RGBA: color liso del trazo y alfa según cuánto
    más oscuro es cada píxel que el fondo local. Así no arrastra el fondo (ni halo ni rectángulo).

    El fondo local se estima con un cierre (máximo y luego mínimo) más ancho que el trazo, que
    borra lo oscuro y fino y conserva las manchas del papel; el alfa va de 0 (ruido del fondo) a
    255 (trazo pleno) con una rampa entre ambos, que deja los bordes suaves. `color`: el del trazo
    en la capa (por defecto, la media del trazo pleno original)."""
    caja = img.crop(origen).convert("RGB")
    luz = caja.convert("L")
    fondo = luz.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.MinFilter(21)).filter(ImageFilter.GaussianBlur(4))
    oscuro = ImageChops.subtract(fondo, luz)
    histo = oscuro.histogram()
    # Trazo pleno: lo que oscurece el 0.5 % más oscuro de la caja (la firma ocupa bastante más).
    total, acumulado, pleno = sum(histo), 0, 255
    for valor in range(255, -1, -1):
        acumulado += histo[valor]
        if acumulado >= 0.005 * total:
            pleno = valor
            break
    ruido = max(8, round(pleno * 0.25))
    pleno = max(ruido + 8, round(pleno * 0.8))
    alfa = oscuro.point(lambda v: max(0, min(255, round((v - ruido) * 255 / (pleno - ruido)))))
    # Fuera de los alrededores del trazo, nada: quita las motas sueltas del papel.
    cerca = alfa.point(lambda v: 255 if v >= 128 else 0).filter(ImageFilter.MaxFilter(9))
    alfa = ImageChops.multiply(alfa, cerca)
    # Color del trazo: media de los píxeles plenamente opacos.
    nucleo = alfa.point(lambda v: 255 if v == 255 else 0)
    if nucleo.getbbox() is None:
        raise ValueError(f"firma: no se encuentra un trazo oscuro en {origen}")
    if color is None:
        color = tuple(round(c) for c in ImageStat.Stat(caja, nucleo).mean)
    capa = Image.new("RGBA", caja.size, color + (0,))
    capa.putalpha(alfa)
    return capa


DILATAR_BORRADO = 3  # px que se ensancha el trazo al borrarlo: cubre su borde antialias y el halo


def mascara_firma(img: Image.Image, origen: tuple[int, int, int, int]) -> Image.Image:
    """Máscara (L, 0/255, del tamaño de la caja `origen`) del trazo que extrae `capa_firma`,
    ensanchada `DILATAR_BORRADO` px: lo único que `borrar_firma` repinta."""
    alfa = capa_firma(img, origen).getchannel("A")
    return alfa.point(lambda v: 255 if v else 0).filter(ImageFilter.MaxFilter(2 * DILATAR_BORRADO + 1))


def _membrana(dif: Image.Image, mascara: Image.Image) -> Image.Image:
    """Rellena la máscara de `dif` interpolando suavemente sus valores del borde (difusión de
    gruesa a fina); fuera de la máscara no cambia nada."""
    fuera = ImageChops.invert(mascara)
    anillo = ImageChops.multiply(fuera, mascara.filter(ImageFilter.MaxFilter(5)))
    cur = dif.copy()
    cur.paste(
        tuple(round(c) for c in ImageStat.Stat(dif, anillo).mean), mascara.getbbox(), mascara.crop(mascara.getbbox())
    )
    for radio, veces in ((16, 20), (8, 30), (4, 40), (2, 60), (1, 80)):
        for _ in range(veces):
            cur.paste(cur.filter(ImageFilter.GaussianBlur(radio)), (0, 0), mascara)
    return cur


def _fuente_de_relleno(img: Image.Image, caja: tuple[int, int, int, int], mascara: Image.Image) -> tuple[int, int]:
    """Desplazamiento (dx, dy) de la zona vecina, del mismo tamaño que `caja`, cuyo fondo más se
    parece al de alrededor del trazo, sin tocar el trazo (ni a 8 px de él)."""
    x0, y0, x1, y1 = caja
    ancho, alto = x1 - x0, y1 - y0
    zona = img.crop(caja)
    anillo = ImageChops.subtract(mascara.filter(ImageFilter.MaxFilter(9)), mascara)
    ancha = mascara.filter(ImageFilter.MaxFilter(17))

    def coste(dx: int, dy: int) -> float | None:
        if x0 + dx < 0 or y0 + dy < 0 or x1 + dx > img.width or y1 + dy > img.height:
            return None
        if abs(dx) < ancho and abs(dy) < alto:
            movida = Image.new("L", mascara.size, 0)
            movida.paste(ancha, (-dx, -dy))
            if ImageChops.multiply(movida, ancha).getbbox() is not None:
                return None
        fuente = img.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy))
        return sum(v * v for v in ImageStat.Stat(ImageChops.difference(zona, fuente), anillo).rms)

    def mejor(candidatos):
        costes = [(c, d) for d in candidatos if (c := coste(*d)) is not None]
        if not costes:
            raise ValueError(f"firma: no hay fondo vecino libre para borrar {caja}")
        return min(costes)[1]

    dx, dy = mejor((dx, dy) for dy in range(-2 * alto, 2 * alto + 1, 8) for dx in range(-ancho, ancho + 1, 8))
    return mejor((dx + i, dy + j) for j in range(-6, 7, 2) for i in range(-6, 7, 2))


def borrar_firma(img: Image.Image, origen: tuple[int, int, int, int]) -> Image.Image:
    """Copia del original sin el trazo de la firma de la caja `origen`. Solo se repintan los píxeles
    de `mascara_firma`: con la textura de una zona vecina sin trazo (la que mejor encaja con el fondo
    de alrededor) más una corrección suave que la empalma, sin costura, con el borde de la máscara
    (clonado con ajuste de color, tipo Poisson). Ningún píxel fuera de la máscara cambia."""
    mascara = mascara_firma(img, origen)
    rgb = img.convert("RGB")
    dx, dy = _fuente_de_relleno(rgb, origen, mascara)
    zona = rgb.crop(origen)
    fuente = rgb.crop((origen[0] + dx, origen[1] + dy, origen[2] + dx, origen[3] + dy))
    correccion = _membrana(ImageChops.subtract(zona, fuente, 1.0, 128), mascara)
    relleno = ImageChops.add(fuente, correccion, 1.0, -128)
    salida = rgb.copy()
    salida.paste(relleno, origen[:2], mascara)
    return salida


def aplicar_firma(img: Image.Image, firma: Firma) -> Image.Image:
    """Copia del original con la firma de `firma.origen` repetida, escalada, en `firma.destino`
    (y, con `borrar_origen`, borrada de su sitio). Solo cambian los píxeles bajo el trazo copiado
    (y bajo el borrado); el original no se toca."""
    capa = capa_firma(img, firma.origen, firma.color)
    if firma.escala != 1:
        tam = (round(capa.width * firma.escala), round(capa.height * firma.escala))
        capa = capa.resize(tam, Image.Resampling.LANCZOS)
    x, y = firma.destino
    if x < 0 or y < 0 or x + capa.width > img.width or y + capa.height > img.height:
        raise ValueError(f"firma: el destino {firma.destino} se sale de la ilustración")
    salida = borrar_firma(img, firma.origen) if firma.borrar_origen else img.convert("RGB")
    salida.paste(capa.convert("RGB"), (x, y), capa.getchannel("A"))
    return salida


def sin_firma_original(img: Image.Image, config: Arte) -> Image.Image:
    """El original, sin su firma si la configuración pide borrarla de su sitio."""
    if config.firma is not None and config.firma.borrar_origen:
        return borrar_firma(img, config.firma.origen)
    return img


@dataclass(frozen=True)
class Portada:
    """Portada entregada como arte final: ya trae todo su texto y solo se recorta en vertical.

    El original tiene el ancho de la página y es más alto; se quitan `recorte_superior` px de
    arriba y lo que sobre por abajo, sin escalar, para que el contenido quede en la zona segura."""

    archivo: str
    recorte_superior: int
    tamano: tuple[int, int] | None = None
    notas: str = ""

    def __post_init__(self) -> None:
        if self.recorte_superior < 0:
            raise ValueError(f"{self.archivo}: recorte_superior no puede ser negativo")


def cargar_portada(archivo: Path) -> Portada | None:
    """Entrada «portada» de scripts/arte-2027.json, o None si no la hay (se usa la portada de respaldo)."""
    e = json.loads(archivo.read_text(encoding="utf-8")).get("portada")
    if not e:
        return None
    return Portada(
        archivo=e["archivo"],
        recorte_superior=e["recorte_superior"],
        tamano=tuple(e["tamano"]) if e.get("tamano") else None,
        notas=e.get("notas", ""),
    )


def recortar_portada(ruta: Path, config: Portada, lienzo: tuple[int, int]) -> Image.Image:
    """Arte final de la portada recortado a `lienzo` sin escalar ni dibujar nada encima."""
    ancho, alto = lienzo
    with Image.open(ruta) as img:
        img = ImageOps.exif_transpose(img)
        if config.tamano is not None and img.size != config.tamano:
            raise ValueError(f"{ruta.name}: mide {img.size}, la configuración dice {config.tamano}")
        if img.width != ancho:
            raise ValueError(f"{ruta.name}: mide {img.width} px de ancho; la página, {ancho} (no se escala)")
        if img.height < config.recorte_superior + alto:
            raise ValueError(f"{ruta.name}: con recorte_superior={config.recorte_superior} no llega a {alto} px")
        if img.mode in ("RGBA", "LA", "P"):
            img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img.convert("RGBA"))
        return img.convert("RGB").crop((0, config.recorte_superior, ancho, config.recorte_superior + alto))


CUBRIR, ARRIBA = "cubrir", "arriba"


@dataclass(frozen=True)
class Colocacion:
    """Dónde va el original entero (con su sangrado propio, si lo trae) en la página."""

    x: int
    y: int
    ancho: int
    alto: int
    escala: float  # px de la página por px del original
    fin_arte: float
    util: tuple[float, float, float, float]  # caja en la página de la parte útil (sin sangrado propio)
    modo: str = CUBRIR  # cubrir: tapa todo el corte | arriba: a todo el ancho, pegada arriba
    inicio_arte: float = 0.0
    desplazamiento: int = 0  # px que se subió la ilustración (ya descontados de y y util)
    velo: float | None = None
    holgura: int | None = None
    respiro: float | None = None

    @property
    def y_fin_arte(self) -> float:
        return self.util[1] + self.fin_arte * (self.util[3] - self.util[1])

    @property
    def y_velo(self) -> float | None:
        """Borde superior del velo del artista en la página (None si no lo hay)."""
        if self.velo is None:
            return None
        return self.util[1] + self.velo * (self.util[3] - self.util[1])

    @property
    def y_inicio_arte(self) -> float:
        return self.util[1] + self.inicio_arte * (self.util[3] - self.util[1])

    @property
    def dpi(self) -> float:
        """Resolución efectiva del original impreso (la página va a 300 DPI)."""
        return 300 / self.escala

    @property
    def caja(self) -> tuple[int, int, int, int]:
        return self.x, self.y, self.x + self.ancho, self.y + self.alto


def colocar(
    tamano: tuple[int, int],
    corte: tuple[int, int, int, int],
    fin_arte: float = 1.0,
    recorte: tuple[int, int, int, int] = (0, 0, 0, 0),
    inicio_arte: float = 0.0,
    desplazamiento: int = 0,
    velo: float | None = None,
    holgura: int | None = None,
    respiro: float | None = None,
) -> Colocacion:
    """Escala uniforme y posición para que la parte útil del original cubra el corte, centrada.

    Si a todo el ancho del corte se queda lejos del alto (ilustraciones casi cuadradas), va a todo
    el ancho y pegada arriba (modo «arriba»). `desplazamiento` sube la ilustración esos px sin
    cambiar la escala (ver `desplazamiento_maximo`)."""
    ancho, alto = tamano
    izq, arriba, der, abajo = recorte
    uw, uh = ancho - izq - der, alto - arriba - abajo
    x0, y0, x1, y1 = corte
    wc, hc = x1 - x0, y1 - y0
    # Solo las que se quedan muy cortas van arriba; las que casi llegan (abril, 3307 × 5100) se
    # escalan un poco más para cubrir el corte, con 1–2 px de sobra a los lados.
    modo = CUBRIR if uh * wc / uw >= 0.95 * hc else ARRIBA
    escala = max(wc / uw, hc / uh) if modo == CUBRIR else wc / uw
    while True:
        w, h = round(ancho * escala), round(alto * escala)
        sx, sy = w / ancho, h / alto
        x = round((x0 + x1) / 2 - (izq + uw / 2) * sx)
        y = round((y0 + y1) / 2 - (arriba + uh / 2) * sy) if modo == CUBRIR else round(y0 - arriba * sy)
        util = (x + izq * sx, y + arriba * sy, x + (ancho - der) * sx, y + (alto - abajo) * sy)
        cubre_x = util[0] <= x0 and util[2] >= x1
        cubre_y = util[1] <= y0 and (util[3] >= y1 or modo == ARRIBA)
        if cubre_x and cubre_y:
            d = desplazamiento
            util = (util[0], util[1] - d, util[2], util[3] - d)
            return Colocacion(x, y - d, w, h, escala, fin_arte, util, modo, inicio_arte, d, velo, holgura, respiro)
        escala *= 1.0002  # el redondeo dejó 1 px sin cubrir


def desplazamiento_maximo(col: Colocacion, corte: tuple[int, int, int, int], respiro: float) -> int:
    """Cuánto puede subir la ilustración: hasta que su arte esencial (`inicio_arte`) quede a
    `respiro` (fracción del alto del corte) del borde superior del corte; si la ilustración trae su
    propio respiro, manda el suyo. Las casi cuadradas no suben."""
    if col.respiro is not None:
        respiro = col.respiro
    if col.modo != CUBRIR:
        return 0
    limite = corte[1] + respiro * (corte[3] - corte[1])
    return max(0, math.floor(col.y_inicio_arte - limite))


# ---------------------------------------------------------------- sangrado


def _ida_y_vuelta(franja: Image.Image, largo: int, vertical: bool) -> Image.Image:
    """Repite una franja en espejo (reflejada, normal, reflejada…) hasta cubrir `largo` px."""
    espejo = ImageOps.flip if vertical else ImageOps.mirror
    tam = (franja.width, largo) if vertical else (largo, franja.height)
    salida = Image.new(franja.mode, tam)
    paso = franja.height if vertical else franja.width
    pos, pieza = 0, espejo(franja)
    while pos < largo:
        salida.paste(pieza, (0, pos) if vertical else (pos, 0))
        pos += paso
        pieza = espejo(pieza)
    return salida


def _continuar(fila: Image.Image, largo: int) -> Image.Image:
    """Prolonga hacia abajo el color del borde inferior (suavizado en horizontal, sin copiar formas)."""
    linea = fila.resize((fila.width, 1), Image.Resampling.BOX).filter(ImageFilter.BoxBlur(12))
    return linea.resize((fila.width, largo), Image.Resampling.NEAREST)


def rellenar(arte: Image.Image, col: Colocacion, lienzo: tuple[int, int]) -> Image.Image:
    """Página con el arte ya escalado en `col` y el resto (sangrado) en espejo de sus bordes."""
    ancho_l, alto_l = lienzo
    px0, py0 = max(0, col.x), max(0, col.y)
    px1, py1 = min(ancho_l, col.x + col.ancho), min(alto_l, col.y + col.alto)
    arte = arte.crop((px0 - col.x, py0 - col.y, px1 - col.x, py1 - col.y))
    w, h = arte.size
    columna = Image.new("RGB", (w, alto_l))
    columna.paste(arte, (0, py0))
    if py0 > 0:
        columna.paste(_ida_y_vuelta(arte.crop((0, 0, w, min(h, py0))), py0, True), (0, 0))
    abajo = alto_l - py1
    if abajo > 0:
        if col.modo == ARRIBA:
            relleno = _continuar(arte.crop((0, h - 6, w, h)), abajo)
        else:
            relleno = _ida_y_vuelta(arte.crop((0, h - min(h, abajo), w, h)), abajo, True)
        columna.paste(relleno, (0, py1))
    pagina = Image.new("RGB", lienzo)
    pagina.paste(columna, (px0, 0))
    if px0 > 0:
        pagina.paste(_ida_y_vuelta(columna.crop((0, 0, min(w, px0), alto_l)), px0, False), (0, 0))
    derecha = ancho_l - px1
    if derecha > 0:
        franja = columna.crop((w - min(w, derecha), 0, w, alto_l))
        pagina.paste(_ida_y_vuelta(franja, derecha, False), (px1, 0))
    return pagina


def abrir_arte(ruta: Path, config: Arte) -> Image.Image:
    """Original entero en RGB (con su sangrado propio: `componer` lo aprovecha en el sangrado)."""
    with Image.open(ruta) as img:
        img = ImageOps.exif_transpose(img)
        if config.tamano is not None and img.size != config.tamano:
            raise ValueError(f"{ruta.name}: mide {img.size}, la configuración dice {config.tamano}")
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            fondo = Image.new("RGBA", img.size, (255, 255, 255, 255))
            img = Image.alpha_composite(fondo, img)
        return img.convert("RGB")


def colocar_arte(
    tamano: tuple[int, int], config: Arte, corte: tuple[int, int, int, int], desplazamiento: int = 0
) -> Colocacion:
    """`colocar` con los datos de la configuración de la ilustración."""
    return colocar(
        tamano,
        corte,
        config.fin_arte,
        config.recorte,
        config.inicio_arte,
        desplazamiento,
        config.velo,
        config.holgura,
        config.respiro,
    )


def componer(
    img: Image.Image,
    config: Arte,
    lienzo: tuple[int, int],
    corte: tuple[int, int, int, int],
    desplazamiento: int = 0,
) -> tuple[Image.Image, Colocacion]:
    col = colocar_arte(img.size, config, corte, desplazamiento)
    arte = sin_firma_original(img, config).resize((col.ancho, col.alto), Image.Resampling.LANCZOS)
    pagina = rellenar(arte, col, lienzo)
    if config.firma is not None:
        _pegar_firma(pagina, img, config.firma, col)
    return pagina, col


def franja_bajo_panel(
    img: Image.Image,
    config: Arte,
    lienzo: tuple[int, int],
    corte: tuple[int, int, int, int],
    desplazamiento: int = 0,
) -> Image.Image | None:
    """Página para la franja que asoma bajo el panel de la cuadrícula (hasta el corte y el sangrado),
    o None si es la misma que la de `componer`: la ilustración en su sitio llega hasta abajo.

    - Subida (`desplazamiento`): la ilustración sin subir, es decir, su borde inferior real donde
      lo encuadra el corte. Lo que se ve encima del panel y lo que asoma debajo son partes
      distintas del original (el tramo subido queda entero tras el panel), sin repetir nada.
    - Casi cuadrada (modo «arriba»): debajo no hay arte. Se repite la franja inferior de la propia
      ilustración, sin reflejar, con su última fila en el corte (y el sangrado en espejo): parece la
      continuación del dibujo y no una franja de color plano.

    La firma copiada (`firma`) no se pinta aquí: va por encima del panel."""
    col = colocar_arte(img.size, config, corte, desplazamiento)
    if col.modo == ARRIBA:
        bajar = round(corte[3] - col.util[3])
        baja = replace(col, y=col.y + bajar, modo=CUBRIR)
    elif desplazamiento:
        baja = colocar_arte(img.size, config, corte)
    else:
        return None
    arte = sin_firma_original(img, config).resize((baja.ancho, baja.alto), Image.Resampling.LANCZOS)
    return rellenar(arte, baja, lienzo)


def _pegar_firma(pagina: Image.Image, img: Image.Image, firma: Firma, col: Colocacion) -> None:
    """Pega en la página solo la zona de la firma copiada, después del sangrado en espejo: así la
    firma no se refleja en el sangrado si cae cerca de un borde."""
    con_firma = aplicar_firma(img, firma).resize((col.ancho, col.alto), Image.Resampling.LANCZOS)
    sx, sy = col.ancho / img.width, col.alto / img.height
    x0, y0 = firma.destino
    ancho = (firma.origen[2] - firma.origen[0]) * firma.escala
    alto = (firma.origen[3] - firma.origen[1]) * firma.escala
    margen = math.ceil(3 * max(sx, sy)) + 2  # alcance del filtro de escalado (Lanczos: 3 px del original)
    caja = (
        max(0, math.floor(x0 * sx) - margen),
        max(0, math.floor(y0 * sy) - margen),
        min(col.ancho, math.ceil((x0 + ancho) * sx) + margen),
        min(col.alto, math.ceil((y0 + alto) * sy) + margen),
    )
    pagina.paste(con_firma.crop(caja), (col.x + caja[0], col.y + caja[1]))
