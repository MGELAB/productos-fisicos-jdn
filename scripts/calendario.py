"""Genera las 13 páginas del calendario 2027 para el producto «Wall Calendar (blank)»
de Printful (id 804), con meses, días y fiestas en español y códigos QR a los episodios.

Uso:
    python scripts/calendario.py --imagenes assets/calendario-2027 --salida dist/calendario-2027
    python scripts/calendario.py --mes 12 --imagen-mes ruta/ilustracion.png   # solo un mes

Ilustración de cada mes: la que `scripts/arte-2027.json` asigna a ese mes (campo «mes») si está en
--imagenes; si no, el archivo que empiece por 01-…12- (jpg o png). La portada: el arte final de la
entrada «portada» de arte-2027.json (solo se recorta, sin dibujar encima); si no está, 00-portada.*.
Las que falten se dejan con fondo liso para poder revisar el diseño.

La ilustración ocupa la parte de arriba sin que el panel crema de la cuadrícula tape su arte
esencial (ver composicion.py); su fondo se extiende hasta el sangrado. Debajo de la cuadrícula
va el logo de JDN.
"""

from __future__ import annotations

import argparse
import calendar
import json
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache
from pathlib import Path

import composicion
import segno
from composicion import Colocacion
from PIL import Image, ImageDraw, ImageFont, ImageOps

# Medidas de la plantilla oficial de Printful (3772 × 5250 px a 300 DPI).
ANCHO, ALTO = 3772, 5250
# Línea de corte del 11″×17″ (3305 × 5103 px), centrada: la más estrecha de los dos tamaños.
CORTE = (234, 74, 3539, 5177)
# Nada importante fuera de este margen.
SEGURO = (289, 281, 3483, 5090)

# Panel crema de la cuadrícula: 2190 px (41.7 % del alto). Arriba de él solo hay ilustración;
# el arte esencial de cada ilustración termina como muy abajo en LIMITE_ARTE (ver composicion.py).
PANEL = (269, 2920, 3503, 5110)
RADIO_PANEL = 56
OPACIDAD_PANEL = 255  # opaco: el texto pequeño necesita fondo limpio y no se debe intuir arte detrás
HOLGURA_ARTE = 30
LIMITE_ARTE = PANEL[1] - HOLGURA_ARTE
ZONA_CUADRICULA = (289, 2940, 3483, 5090)

# Cuadrícula (todo dentro de ZONA_CUADRICULA). 6 filas de 285 px = 0.95″.
MARGEN_X = 30
X0, X1 = ZONA_CUADRICULA[0] + MARGEN_X, ZONA_CUADRICULA[2] - MARGEN_X
Y_TITULO = 2945
TAM_TITULO = 110
Y_CABECERA = 3095
Y_REJILLA, Y_FIN_REJILLA = 3140, 4850
Y_PIE = 4880
# Logo de JDN centrado bajo la cuadrícula: 1.1″ de ancho.
LOGO = Path(__file__).resolve().parents[1] / "assets/marca/jdn-logo-color.png"
ANCHO_LOGO = 330
Y_LOGO = 4903

# QR: 6 px por módulo (0.02″) y 2 módulos de zona de silencio en blanco (alrededor la celda es clara).
# Con URLs de Spotify (versión 4, 33 módulos) el símbolo mide 198 px (0.66″) y el recuadro 222 px.
PX_MODULO = 6
ZONA_SILENCIO = 2
RELLENO_CELDA = 12
MARGEN_QR = 6  # el QR se acerca más al borde de la celda que el texto
TAM_ETIQUETA = (38, 36, 34, 32, 30, 29)  # px a 300 DPI; 29 px ≈ 7 pt reales
TAM_ETIQUETA_MIN = TAM_ETIQUETA[-1]
TAM_NUMERO = 64
TAM_LEYENDA = 28
MAX_LINEAS_CON_QR = 5  # columna estrecha a la izquierda del QR
MAX_LINEAS_SIN_QR = 3

MESES = [
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]
DIAS_DOMINGO = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"]
DIAS_LUNES = DIAS_DOMINGO[1:] + DIAS_DOMINGO[:1]
PIE = "Escanea el código QR de cada fiesta para escuchar el podcast · juandiegonetwork.com"

# Paleta tomada de la portada.
CREMA = (251, 246, 236)
CREMA_VACIA = (240, 230, 212)
CREMA_SOLEMNIDAD = (245, 228, 194)
CREMA_DOMINGO = (234, 243, 239)
MARRON = (90, 62, 40)
DORADO = (185, 131, 58)
OCRE_OSCURO = (138, 90, 28)
TURQUESA = (31, 122, 128)
LINEA = (214, 194, 160)

# Fuentes: Montserrat (títulos) y Lato (texto), las de la portada. Paquetes de Debian/Ubuntu
# fonts-montserrat y fonts-lato; si no están, DejaVu.
_RAIZ_FUENTES = Path("/usr/share/fonts/truetype")
_FUENTES = {
    "titulo": ("montserrat/Montserrat-BoldItalic.ttf", "dejavu/DejaVuSerif-BoldItalic.ttf"),
    "anio": ("montserrat/Montserrat-ExtraBold.ttf", "dejavu/DejaVuSans-Bold.ttf"),
    "cabecera": ("montserrat/Montserrat-SemiBold.ttf", "dejavu/DejaVuSans-Bold.ttf"),
    "numero": ("montserrat/Montserrat-SemiBold.ttf", "dejavu/DejaVuSans-Bold.ttf"),
    "texto": ("lato/Lato-Regular.ttf", "dejavu/DejaVuSans.ttf"),
    "texto_negrita": ("lato/Lato-Bold.ttf", "dejavu/DejaVuSans-Bold.ttf"),
    "texto_cursiva": ("lato/Lato-Italic.ttf", "dejavu/DejaVuSans-Oblique.ttf"),
}


def ruta_fuente(estilo: str) -> str:
    preferida, alternativa = _FUENTES[estilo]
    ruta = _RAIZ_FUENTES / preferida
    return str(ruta if ruta.exists() else _RAIZ_FUENTES / alternativa)


@cache
def fuente(estilo: str, tamano: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(ruta_fuente(estilo), tamano)


# ---------------------------------------------------------------- datos


@dataclass(frozen=True)
class Fiesta:
    fecha: date
    etiqueta: str
    rango: str  # S, F, M, T u otro
    nota: str = ""
    url: str = ""
    podcast: str = ""

    @property
    def qr(self) -> bool:
        return bool(self.url)


def pascua(anio: int) -> date:
    """Domingo de Pascua (calendario gregoriano, algoritmo anónimo de Meeus/Jones/Butcher)."""
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mes, dia = divmod(h + l_ - 7 * m + 114, 31)
    return date(anio, mes, dia + 1)


def fiestas_moviles(anio: int) -> dict[date, str]:
    p = pascua(anio)
    return {
        p - timedelta(days=46): "Miércoles de Ceniza",
        p - timedelta(days=7): "Domingo de Ramos",
        p - timedelta(days=2): "Viernes Santo",
        p: "Pascua",
        p + timedelta(days=49): "Pentecostés",
    }


def cargar_fiestas(archivo: Path) -> dict[date, Fiesta]:
    """Lee scripts/fiestas-2027.json: {"fiestas": [{"fecha": "2027-12-12", "etiqueta": …}, …]}."""
    datos = json.loads(archivo.read_text(encoding="utf-8"))
    fiestas: dict[date, Fiesta] = {}
    for e in datos["fiestas"]:
        f = Fiesta(
            fecha=date.fromisoformat(e["fecha"]),
            etiqueta=e["etiqueta"],
            rango=e["rango"],
            nota=e.get("nota", ""),
            url=e.get("url", "") if e.get("qr") else "",
            podcast=e.get("podcast", "") if e.get("qr") else "",
        )
        if f.fecha in fiestas:
            raise ValueError(f"fecha repetida en {archivo}: {f.fecha}")
        fiestas[f.fecha] = f
    return fiestas


def semanas(anio: int, mes: int, empieza_domingo: bool = True) -> list[list[int]]:
    """Semanas del mes; 0 = celda vacía."""
    primer_dia = calendar.SUNDAY if empieza_domingo else calendar.MONDAY
    return calendar.Calendar(firstweekday=primer_dia).monthdayscalendar(anio, mes)


# ---------------------------------------------------------------- QR


def imagen_qr(url: str, px_modulo: int = PX_MODULO, borde: int = ZONA_SILENCIO) -> Image.Image:
    """QR negro sobre blanco, corrección M o superior (segno sube el nivel si cabe en la misma versión)."""
    qr = segno.make(url, error="m", micro=False, boost_error=True)
    filas = list(qr.matrix_iter(scale=1, border=borde))
    lado = len(filas)
    img = Image.new("1", (lado, lado), 1)
    img.putdata([0 if modulo else 1 for fila in filas for modulo in fila])
    return img.resize((lado * px_modulo, lado * px_modulo), Image.Resampling.NEAREST).convert("RGB")


@cache
def lado_qr(url: str) -> int:
    return imagen_qr(url).width


# ---------------------------------------------------------------- maquetación de celdas


@dataclass(frozen=True)
class Caja:
    x0: float
    y0: float
    x1: float
    y1: float

    def dentro_de(self, otra: Caja) -> bool:
        return self.x0 >= otra.x0 and self.y0 >= otra.y0 and self.x1 <= otra.x1 and self.y1 <= otra.y1

    def cruza(self, otra: Caja) -> bool:
        return self.x0 < otra.x1 and otra.x0 < self.x1 and self.y0 < otra.y1 and otra.y0 < self.y1


@dataclass
class MaquetaCelda:
    numero: Caja
    qr: Caja | None
    leyenda: Caja | None
    etiqueta: Caja | None
    lineas: list[str]
    lineas_nota: int
    tamano_etiqueta: int
    cabe: bool


def partir_lineas(texto: str, ancho: float, f: ImageFont.FreeTypeFont) -> list[str]:
    lineas: list[str] = []
    actual = ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if not actual or f.getlength(prueba) <= ancho:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def estilo_etiqueta(rango: str) -> str:
    return {"S": "texto_negrita", "F": "texto_negrita", "M": "texto"}.get(rango, "texto_cursiva")


def interlineado(tamano: int) -> int:
    return round(tamano * 1.18)


def maquetar_celda(celda: Caja, fiesta: Fiesta | None, tamanos: tuple[int, ...] = TAM_ETIQUETA) -> MaquetaCelda:
    """Coloca número, QR, leyenda «Escucha» y etiqueta dentro de la celda.

    Con QR: el QR arriba a la derecha, la leyenda con los audífonos debajo de él y la etiqueta en la
    columna de la izquierda, bajo el número. Sin QR: la etiqueta a todo el ancho bajo el número.
    Prueba los tamaños de letra de mayor a menor y se queda con el primero que cabe.
    """
    p = RELLENO_CELDA
    f_num = fuente("numero", TAM_NUMERO)
    alto_num = f_num.getbbox("28")[3]
    numero = Caja(celda.x0 + p + 2, celda.y0 + p, celda.x0 + p + 2 + f_num.getlength("28"), celda.y0 + p + alto_num)
    if fiesta is None:
        return MaquetaCelda(numero, None, None, None, [], 0, 0, True)

    qr = leyenda = None
    x_fin_texto = celda.x1 - p
    max_lineas = MAX_LINEAS_SIN_QR
    if fiesta.qr:
        lado = lado_qr(fiesta.url)
        qr = Caja(celda.x1 - MARGEN_QR - lado, celda.y0 + MARGEN_QR, celda.x1 - MARGEN_QR, celda.y0 + MARGEN_QR + lado)
        f_ley = fuente("texto_negrita", TAM_LEYENDA)
        ancho_ley = TAM_LEYENDA * 1.25 + 8 + f_ley.getlength("Escucha")
        x_medio = (qr.x0 + qr.x1) / 2
        leyenda = Caja(x_medio - ancho_ley / 2, qr.y1 + 4, x_medio + ancho_ley / 2, qr.y1 + 4 + TAM_LEYENDA * 1.25)
        x_fin_texto = qr.x0 - 7
        max_lineas = MAX_LINEAS_CON_QR
    y_texto = numero.y1 + 12

    ancho = x_fin_texto - (celda.x0 + p)
    alto_disponible = celda.y1 - p - y_texto
    for tamano in tamanos:
        f = fuente(estilo_etiqueta(fiesta.rango), tamano)
        lineas = partir_lineas(fiesta.etiqueta, ancho, f)
        nota = partir_lineas(fiesta.nota, ancho, fuente("texto_cursiva", tamano)) if fiesta.nota else []
        alto = interlineado(tamano) * (len(lineas) + len(nota))
        cabe = (
            alto <= alto_disponible
            and len(lineas) + len(nota) <= max_lineas
            and all(f.getlength(linea) <= ancho for linea in lineas)
            and all(fuente("texto_cursiva", tamano).getlength(linea) <= ancho for linea in nota)
        )
        if cabe:
            break
    etiqueta = Caja(celda.x0 + p, y_texto, x_fin_texto, y_texto + alto)
    return MaquetaCelda(numero, qr, leyenda, etiqueta, lineas + nota, len(nota), tamano, cabe)


def tamano_etiqueta_mes(anio: int, mes: int, fiestas: dict[date, Fiesta], empieza_domingo: bool = True) -> int:
    """Mayor tamaño de etiqueta con el que caben todas las fiestas del mes (mismo tamaño en toda la página)."""
    celdas = [(date(anio, mes, dia), celda) for dia, celda in celdas_mes(anio, mes, empieza_domingo) if dia]
    for tamano in TAM_ETIQUETA:
        if all(maquetar_celda(c, fiestas.get(d), (tamano,)).cabe for d, c in celdas):
            return tamano
    return TAM_ETIQUETA_MIN


def tamano_etiqueta_anio(anio: int, fiestas: dict[date, Fiesta], empieza_domingo: bool = True) -> int:
    """El mismo tamaño en las 12 páginas: el del mes más apretado."""
    return min(tamano_etiqueta_mes(anio, mes, fiestas, empieza_domingo) for mes in range(1, 13))


def celdas_mes(anio: int, mes: int, empieza_domingo: bool = True) -> list[tuple[int, Caja]]:
    filas = semanas(anio, mes, empieza_domingo)
    ancho = (X1 - X0) / 7
    alto = (Y_FIN_REJILLA - Y_REJILLA) / len(filas)
    salida = []
    for f, semana in enumerate(filas):
        for c, dia in enumerate(semana):
            caja = Caja(X0 + c * ancho, Y_REJILLA + f * alto, X0 + (c + 1) * ancho, Y_REJILLA + (f + 1) * alto)
            salida.append((dia, caja))
    return salida


# ---------------------------------------------------------------- dibujo


def cubrir(ruta: Path | None, tamano: tuple[int, int] = (ANCHO, ALTO)) -> Image.Image:
    """Ilustración escalada tipo «cover» y centrada (portada); fondo crema si no hay imagen."""
    if ruta is None:
        return Image.new("RGB", tamano, CREMA_VACIA)
    with Image.open(ruta) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            fondo = Image.new("RGBA", img.size, CREMA + (255,))
            img = Image.alpha_composite(fondo, img.convert("RGBA"))
        return ImageOps.fit(img.convert("RGB"), tamano, method=Image.Resampling.LANCZOS)


def fondo_mes(ruta: Path | None, config: composicion.Arte | None = None) -> tuple[Image.Image, Colocacion | None]:
    """Ilustración colocada sin pasar de LIMITE_ARTE y con el fondo extendido hasta el sangrado."""
    if ruta is None:
        return Image.new("RGB", (ANCHO, ALTO), CREMA_VACIA), None
    config = config or composicion.ARTE_POR_DEFECTO
    img = composicion.abrir_arte(ruta, config)
    return composicion.componer(img, config, (ANCHO, ALTO), CORTE, LIMITE_ARTE)


def _panel(pagina: Image.Image) -> Image.Image:
    capa = Image.new("RGBA", pagina.size, (0, 0, 0, 0))
    ImageDraw.Draw(capa).rounded_rectangle(PANEL, radius=RADIO_PANEL, fill=CREMA + (OPACIDAD_PANEL,))
    return Image.alpha_composite(pagina.convert("RGBA"), capa).convert("RGB")


def _titulo(draw: ImageDraw.ImageDraw, anio: int, mes: int) -> None:
    f_mes, f_anio = fuente("titulo", TAM_TITULO), fuente("anio", TAM_TITULO)
    nombre, cifra = MESES[mes - 1], f"  {anio}"
    ancho = f_mes.getlength(nombre) + f_anio.getlength(cifra)
    x = (X0 + X1) / 2 - ancho / 2
    draw.text((x, Y_TITULO), nombre, font=f_mes, fill=MARRON, anchor="la")
    draw.text((x + f_mes.getlength(nombre), Y_TITULO), cifra, font=f_anio, fill=DORADO, anchor="la")
    y_linea = Y_TITULO + round(TAM_TITULO * 0.67)
    draw.line([(X0 + 20, y_linea), (x - 60, y_linea)], fill=DORADO, width=4)
    draw.line([(x + ancho + 60, y_linea), (X1 - 20, y_linea)], fill=DORADO, width=4)


def _cabecera(draw: ImageDraw.ImageDraw, empieza_domingo: bool) -> None:
    nombres = DIAS_DOMINGO if empieza_domingo else DIAS_LUNES
    ancho = (X1 - X0) / 7
    f = fuente("cabecera", 42)
    for i, nombre in enumerate(nombres):
        color = TURQUESA if nombre == "Dom" else MARRON
        draw.text((X0 + ancho * i + ancho / 2, Y_CABECERA), nombre.upper(), font=f, fill=color, anchor="mm")
    draw.line([(X0, Y_REJILLA - 10), (X1, Y_REJILLA - 10)], fill=DORADO, width=5)


@cache
def icono_audifonos(alto: int, color: tuple[int, int, int] = TURQUESA) -> Image.Image:
    """Audífonos de diadema dibujados con Pillow (a 4× y reducidos, para que el borde salga suave)."""
    k = 4
    lado = alto * k
    capa = Image.new("L", (lado, lado), 0)
    d = ImageDraw.Draw(capa)
    grosor = round(lado * 0.11)
    # Diadema: semicírculo grueso.
    d.arc((grosor // 2, round(lado * 0.04), lado - grosor // 2, lado * 0.98), 180, 360, fill=255, width=grosor)
    # Cables cortos de la diadema a las orejeras.
    d.rectangle((grosor // 2, lado * 0.5, grosor // 2 + grosor, lado * 0.62), fill=255)
    d.rectangle((lado - grosor // 2 - grosor, lado * 0.5, lado - grosor // 2, lado * 0.62), fill=255)
    # Orejeras.
    ancho_ore = lado * 0.27
    d.rounded_rectangle((0, lado * 0.55, ancho_ore, lado), radius=lado * 0.09, fill=255)
    d.rounded_rectangle((lado - ancho_ore, lado * 0.55, lado, lado), radius=lado * 0.09, fill=255)
    mascara = capa.resize((alto, alto), Image.Resampling.LANCZOS)
    icono = Image.new("RGBA", (alto, alto), color + (0,))
    icono.putalpha(mascara)
    return icono


def _dibujar_celda(
    pagina: Image.Image, draw: ImageDraw.ImageDraw, d: date, celda: Caja, fiesta: Fiesta | None, tamano: int
) -> None:
    m = maquetar_celda(celda, fiesta, (tamano,))
    solemne = fiesta is not None and fiesta.rango == "S"
    if d.weekday() == 6 and not solemne:
        draw.rectangle((celda.x0, celda.y0, celda.x1, celda.y1), fill=CREMA_DOMINGO)
    if solemne:
        draw.rectangle((celda.x0 + 2, celda.y0 + 2, celda.x1 - 2, celda.y1 - 2), fill=CREMA_SOLEMNIDAD)
        draw.rectangle((celda.x0 + 2, celda.y0 + 2, celda.x1 - 2, celda.y0 + 7), fill=DORADO)

    color_num = OCRE_OSCURO if solemne else TURQUESA if d.weekday() == 6 else MARRON
    draw.text((m.numero.x0, m.numero.y0), str(d.day), font=fuente("numero", TAM_NUMERO), fill=color_num, anchor="la")
    if fiesta is None:
        return

    if m.qr is not None:
        pagina.paste(imagen_qr(fiesta.url), (round(m.qr.x0), round(m.qr.y0)))
        alto_icono = round(m.leyenda.y1 - m.leyenda.y0)
        icono = icono_audifonos(alto_icono)
        pagina.paste(icono, (round(m.leyenda.x0), round(m.leyenda.y0)), icono)
        draw.text(
            (m.leyenda.x0 + alto_icono + 8, (m.leyenda.y0 + m.leyenda.y1) / 2 + 2),
            "Escucha",
            font=fuente("texto_negrita", TAM_LEYENDA),
            fill=TURQUESA,
            anchor="lm",
        )

    color = {"S": OCRE_OSCURO, "F": TURQUESA}.get(fiesta.rango, MARRON)
    f = fuente(estilo_etiqueta(fiesta.rango), m.tamano_etiqueta)
    f_nota = fuente("texto_cursiva", m.tamano_etiqueta)
    lineas_etiqueta = len(m.lineas) - m.lineas_nota
    y = m.etiqueta.y0
    for i, linea in enumerate(m.lineas):
        es_nota = i >= lineas_etiqueta
        draw.text(
            (m.etiqueta.x0, y), linea, font=f_nota if es_nota else f, fill=MARRON if es_nota else color, anchor="la"
        )
        y += interlineado(m.tamano_etiqueta)


@cache
def _logo() -> Image.Image | None:
    if not LOGO.exists():
        return None
    with Image.open(LOGO) as img:
        img = img.convert("RGBA")
    return img.resize((ANCHO_LOGO, round(img.height * ANCHO_LOGO / img.width)), Image.Resampling.LANCZOS)


def caja_logo() -> Caja:
    alto = round(870 * ANCHO_LOGO / 1588)
    x = round((X0 + X1) / 2 - ANCHO_LOGO / 2)
    return Caja(x, Y_LOGO, x + ANCHO_LOGO, Y_LOGO + alto)


def pagina_mes(
    anio: int,
    mes: int,
    imagen: Path | None,
    fiestas: dict[date, Fiesta],
    empieza_domingo: bool = True,
    tamano_etiqueta: int | None = None,
    arte: composicion.Arte | None = None,
) -> Image.Image:
    fondo, _ = fondo_mes(imagen, arte)
    pagina = _panel(fondo)
    draw = ImageDraw.Draw(pagina)
    _titulo(draw, anio, mes)
    _cabecera(draw, empieza_domingo)

    tamano = tamano_etiqueta or tamano_etiqueta_anio(anio, fiestas, empieza_domingo)
    for dia, celda in celdas_mes(anio, mes, empieza_domingo):
        if not dia:
            draw.rectangle((celda.x0, celda.y0, celda.x1, celda.y1), fill=CREMA_VACIA)
            continue
        d = date(anio, mes, dia)
        _dibujar_celda(pagina, draw, d, celda, fiestas.get(d), tamano)

    for _dia, celda in celdas_mes(anio, mes, empieza_domingo):
        draw.rectangle((celda.x0, celda.y0, celda.x1, celda.y1), outline=LINEA, width=3)

    draw.text(((X0 + X1) / 2, Y_PIE), PIE, font=fuente("texto_cursiva", 32), fill=MARRON, anchor="mm")
    logo = _logo()
    if logo is not None:
        c = caja_logo()
        pagina.paste(logo, (round(c.x0), round(c.y0)), logo)
    return pagina


def pagina_portada(anio: int, imagen: Path | None, arte_final: composicion.Portada | None = None) -> Image.Image:
    """Portada. Con arte final (entrada «portada» de arte-2027.json) solo se recorta: el cliente ya
    puso logo, título y créditos, y no se dibuja nada encima. Si no, respaldo: la imagen dentro de la
    zona segura sobre blanco, o un rótulo provisional si no hay imagen."""
    if imagen is not None and arte_final is not None:
        return composicion.recortar_portada(imagen, arte_final, (ANCHO, ALTO))
    pagina = Image.new("RGB", (ANCHO, ALTO), "white")
    x0, y0, x1, y1 = SEGURO
    if imagen is None:
        draw = ImageDraw.Draw(pagina)
        draw.text((ANCHO / 2, ALTO / 2), f"Portada {anio}", font=fuente("titulo", 200), fill=MARRON, anchor="mm")
        return pagina
    pagina.paste(cubrir(imagen, (x1 - x0, y1 - y0)), (x0, y0))
    return pagina


def buscar_imagen(carpeta: Path, prefijo: str) -> Path | None:
    for ext in (".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"):
        for ruta in sorted(carpeta.glob(f"{prefijo}*{ext}")):
            return ruta
    return None


def imagen_portada(
    carpeta: Path, arte_final: composicion.Portada | None
) -> tuple[Path | None, composicion.Portada | None]:
    """El arte final de la portada si está en `carpeta`; si no, el archivo «00-portada.*» (respaldo)."""
    if arte_final is not None and (carpeta / arte_final.archivo).exists():
        return carpeta / arte_final.archivo, arte_final
    return buscar_imagen(carpeta, "00"), None


def imagen_y_arte(
    mes: int, carpeta: Path, artes: dict[str, composicion.Arte], imagen: Path | None = None
) -> tuple[Path | None, composicion.Arte | None]:
    """Ilustración del mes: la indicada, la asignada al mes en arte-2027.json o la que empiece por «MM»."""
    if imagen is None:
        asignada = next((a for a in artes.values() if a.mes == mes), None)
        if asignada is not None and (carpeta / asignada.archivo).exists():
            return carpeta / asignada.archivo, asignada
        imagen = buscar_imagen(carpeta, f"{mes:02d}")
    if imagen is None:
        return None, None
    arte = artes.get(imagen.name)
    if arte is None:
        print(f"⚠ {imagen.name} no está en la configuración de arte: se trata entera como arte esencial")
    return imagen, arte


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--anio", type=int, default=2027)
    parser.add_argument("--imagenes", type=Path, default=Path("assets/calendario-2027"))
    parser.add_argument("--salida", type=Path, default=Path("dist/calendario-2027"))
    parser.add_argument("--fiestas", type=Path, default=Path(__file__).with_name("fiestas-2027.json"))
    parser.add_argument("--arte", type=Path, default=Path(__file__).with_name("arte-2027.json"))
    parser.add_argument("--semana", choices=["domingo", "lunes"], default="domingo")
    parser.add_argument("--mes", type=int, choices=range(1, 13), help="genera solo este mes (sin portada)")
    parser.add_argument("--imagen-mes", type=Path, help="ilustración para --mes (si no, se busca en --imagenes)")
    parser.add_argument("--vista-previa", action="store_true", help="también guarda una hoja de contacto pequeña")
    args = parser.parse_args()

    args.salida.mkdir(parents=True, exist_ok=True)
    fiestas = cargar_fiestas(args.fiestas)
    artes = composicion.cargar_artes(args.arte)
    empieza_domingo = args.semana == "domingo"

    paginas = []
    if args.mes is None:
        img, arte_final = imagen_portada(args.imagenes, composicion.cargar_portada(args.arte))
        paginas.append(("00-portada", pagina_portada(args.anio, img, arte_final)))
    for mes in [args.mes] if args.mes else range(1, 13):
        nombre = f"{mes:02d}-{MESES[mes - 1].lower()}"
        img, arte = imagen_y_arte(mes, args.imagenes, artes, args.imagen_mes if args.mes else None)
        paginas.append((nombre, pagina_mes(args.anio, mes, img, fiestas, empieza_domingo, arte=arte)))

    for nombre, pagina in paginas:
        pagina.save(args.salida / f"{nombre}.png", dpi=(300, 300))
        print(f"✔ {nombre}.png")

    if args.vista_previa:
        miniatura = (377, 525)
        hoja = Image.new("RGB", (miniatura[0] * 7, miniatura[1] * 2), "white")
        for i, (_, pagina) in enumerate(paginas):
            hoja.paste(pagina.resize(miniatura), ((i % 7) * miniatura[0], (i // 7) * miniatura[1]))
        hoja.save(args.salida / "vista-previa.jpg", quality=85)
        print("✔ vista-previa.jpg")


if __name__ == "__main__":
    main()
