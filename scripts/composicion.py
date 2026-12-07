"""Coloca cada ilustración en la página sin que el panel de la cuadrícula tape el arte.

Cada ilustración tiene en `scripts/arte-2027.json` su `fin_arte`: la fracción de su altura
donde termina el arte esencial (lo que hay debajo es fondo: nubes, suelo, bruma…). La
ilustración se pega arriba, a todo el ancho del corte si cabe; si su arte esencial bajaría
más allá del panel, se reduce la escala lo justo. Lo que queda sin cubrir (sangrado, laterales,
parte de abajo) se rellena extendiendo el propio fondo de la ilustración: reflejo de los bordes
que se va desenfocando y fundiendo con un degradado de los colores del borde. Todo es local
(Pillow); no se redibuja ni se toca ningún píxel de la ilustración.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageOps

FONDOS = ("reflejo", "degradado", "color")
LADOS = ("estirar", "reflejo")


@dataclass(frozen=True)
class Arte:
    archivo: str
    fin_arte: float
    fondo: str = "reflejo"
    color: tuple[int, int, int] | None = None
    desenfoque: int = 80
    fundido: int = 500
    lados: str = "estirar"  # estirar | reflejo: cómo se rellenan los laterales si el arte no llega al corte
    recorte: tuple[int, int, int, int] = (0, 0, 0, 0)  # px a quitar del original: izq, arriba, der, abajo
    tamano: tuple[int, int] | None = None  # tamaño del original, para comprobarlo y para los tests
    mes: int | None = None
    notas: str = ""

    def __post_init__(self) -> None:
        if not 0 < self.fin_arte <= 1:
            raise ValueError(f"{self.archivo}: fin_arte debe estar entre 0 y 1")
        if self.fondo not in FONDOS:
            raise ValueError(f"{self.archivo}: fondo desconocido {self.fondo!r}")
        if self.lados not in LADOS:
            raise ValueError(f"{self.archivo}: lados desconocido {self.lados!r}")
        if self.fondo == "color" and self.color is None:
            raise ValueError(f"{self.archivo}: el fondo «color» necesita «color»")

    @property
    def tamano_util(self) -> tuple[int, int] | None:
        """Tamaño tras quitar el recorte (p. ej. el sangrado que trae el original)."""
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
            fondo=e.get("fondo", "reflejo"),
            color=tuple(e["color"]) if e.get("color") else None,
            desenfoque=e.get("desenfoque", 80),
            fundido=e.get("fundido", 500),
            lados=e.get("lados", "estirar"),
            recorte=tuple(e.get("recorte", (0, 0, 0, 0))),
            tamano=tuple(e["tamano"]) if e.get("tamano") else None,
            mes=e.get("mes"),
            notas=e.get("notas", ""),
        )
        if a.archivo in artes:
            raise ValueError(f"ilustración repetida en {archivo}: {a.archivo}")
        artes[a.archivo] = a
    meses = [a.mes for a in artes.values() if a.mes]
    if len(meses) != len(set(meses)):
        raise ValueError(f"dos ilustraciones con el mismo mes en {archivo}")
    return artes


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


@dataclass(frozen=True)
class Colocacion:
    x: int
    y: int
    ancho: int
    alto: int
    escala: float  # px de la página por px del original
    fin_arte: float

    @property
    def y_fin_arte(self) -> float:
        return self.y + self.fin_arte * self.alto

    @property
    def dpi(self) -> float:
        """Resolución efectiva del original impreso (la página va a 300 DPI)."""
        return 300 / self.escala

    @property
    def caja(self) -> tuple[int, int, int, int]:
        return self.x, self.y, self.x + self.ancho, self.y + self.alto


def colocar(tamano: tuple[int, int], fin_arte: float, corte: tuple[int, int, int, int], limite: float) -> Colocacion:
    """Escala y posición del arte: arriba en el corte, centrado, a todo el ancho del corte salvo que
    entonces el arte esencial pase de `limite` (borde superior del panel); en ese caso, más pequeño."""
    ancho, alto = tamano
    x0, y0, x1, _ = corte
    escala = min((x1 - x0) / ancho, (limite - y0) / (alto * fin_arte))
    w, h = round(ancho * escala), round(alto * escala)
    col = Colocacion(round((x0 + x1 - w) / 2), y0, w, h, escala, fin_arte)
    if col.y_fin_arte > limite:  # por el redondeo
        col = Colocacion(col.x, col.y, col.ancho, h - 1, (h - 1) / alto, fin_arte)
    return col


# ---------------------------------------------------------------- extensión del fondo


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


def _estirar(franja: Image.Image, largo: int) -> Image.Image:
    """Promedia unas columnas del borde y las estira en horizontal: prolonga los colores sin copiar formas."""
    return franja.resize((1, franja.height), Image.Resampling.BOX).resize((largo, franja.height))


def _reflejar(arte: Image.Image, col: Colocacion, lienzo: tuple[int, int], lados: str = "reflejo") -> Image.Image:
    """Lienzo con el arte en su sitio y el resto relleno con reflejos (o estiramientos) de sus bordes.

    Abajo solo se refleja el fondo (lo que está por debajo de fin_arte)."""
    ancho_l, alto_l = lienzo
    w, h = arte.size
    columna = Image.new("RGB", (w, alto_l))
    columna.paste(arte, (0, col.y))
    if col.y > 0:
        columna.paste(_ida_y_vuelta(arte.crop((0, 0, w, min(h, col.y))), col.y, True), (0, 0))
    abajo = alto_l - (col.y + h)
    if abajo > 0:
        fondo = max(1, round(h * (1 - col.fin_arte)))
        franja = arte.crop((0, h - min(fondo, abajo), w, h))
        columna.paste(_ida_y_vuelta(franja, abajo, True), (0, col.y + h))
    salida = Image.new("RGB", lienzo)
    salida.paste(columna, (col.x, 0))
    derecha = ancho_l - (col.x + w)
    if lados == "estirar":
        borde = max(1, min(w // 2, 12))
        if col.x > 0:
            salida.paste(_estirar(columna.crop((0, 0, borde, alto_l)), col.x), (0, 0))
        if derecha > 0:
            salida.paste(_estirar(columna.crop((w - borde, 0, w, alto_l)), derecha), (col.x + w, 0))
        return salida
    if col.x > 0:
        salida.paste(_ida_y_vuelta(columna.crop((0, 0, min(w, col.x), alto_l)), col.x, False), (0, 0))
    if derecha > 0:
        franja = columna.crop((w - min(w, derecha), 0, w, alto_l))
        salida.paste(_ida_y_vuelta(franja, derecha, False), (col.x + w, 0))
    return salida


def mascara_distancia(col: Colocacion, lienzo: tuple[int, int], rampa: int) -> Image.Image:
    """0 dentro del arte; fuera sube hasta 255 a `rampa` px de su borde (la mayor de las distancias)."""
    ancho_l, alto_l = lienzo
    x0, y0, x1, y1 = col.caja
    vertical = Image.new("L", lienzo, 255)
    vertical.paste(0, (0, y0, ancho_l, y1))
    horizontal = Image.new("L", lienzo, 255)
    horizontal.paste(0, (x0, 0, x1, alto_l))
    if rampa > 0:
        grad = Image.linear_gradient("L")  # 256×256: 0 arriba, 255 abajo
        hacia_abajo = grad.resize((ancho_l, rampa))
        vertical.paste(hacia_abajo, (0, y1))
        vertical.paste(ImageOps.flip(hacia_abajo), (0, y0 - rampa))
        hacia_derecha = grad.transpose(Image.Transpose.ROTATE_90).resize((rampa, alto_l))
        horizontal.paste(hacia_derecha, (x1, 0))
        horizontal.paste(ImageOps.mirror(hacia_derecha), (x0 - rampa, 0))
    return ImageChops.lighter(vertical, horizontal)


def _desenfocar(img: Image.Image, radio: float) -> Image.Image:
    """Desenfoque gaussiano rápido: se hace a escala reducida cuando el radio es grande."""
    factor = max(1, int(radio // 12))
    pequena = img.resize((max(1, img.width // factor), max(1, img.height // factor)), Image.Resampling.BOX)
    pequena = pequena.filter(ImageFilter.GaussianBlur(radio / factor))
    return pequena.resize(img.size, Image.Resampling.BICUBIC)


def extender_fondo(arte: Image.Image, col: Colocacion, config: Arte, lienzo: tuple[int, int]) -> Image.Image:
    """Página completa: el arte intacto en `col` y el fondo extendido alrededor."""
    reflejo = _reflejar(arte, col, lienzo, config.lados)
    if config.fondo == "color":
        campo = Image.new("RGB", lienzo, config.color)
    else:
        campo = _desenfocar(reflejo, 220)
    if config.fondo == "reflejo":
        medio = _desenfocar(reflejo, config.desenfoque)
        cerca = mascara_distancia(col, lienzo, 90)
        base = Image.composite(medio, reflejo, cerca)
    else:
        base = reflejo
    lejos = mascara_distancia(col, lienzo, config.fundido)
    pagina = Image.composite(campo, base, lejos)
    pagina.paste(arte, (col.x, col.y))
    return pagina


def abrir_arte(ruta: Path, config: Arte) -> Image.Image:
    with Image.open(ruta) as img:
        img = ImageOps.exif_transpose(img)
        if config.tamano is not None and img.size != config.tamano:
            raise ValueError(f"{ruta.name}: mide {img.size}, la configuración dice {config.tamano}")
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            fondo = Image.new("RGBA", img.size, (255, 255, 255, 255))
            img = Image.alpha_composite(fondo, img)
        img = img.convert("RGB")
    izq, arriba, der, abajo = config.recorte
    return img.crop((izq, arriba, img.width - der, img.height - abajo))


def componer(
    img: Image.Image, config: Arte, lienzo: tuple[int, int], corte: tuple[int, int, int, int], limite: float
) -> tuple[Image.Image, Colocacion]:
    col = colocar(img.size, config.fin_arte, corte, limite)
    arte = img.resize((col.ancho, col.alto), Image.Resampling.LANCZOS)
    return extender_fondo(arte, col, config, lienzo), col
