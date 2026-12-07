"""Genera las 13 páginas del calendario 2027 para el producto «Wall Calendar (blank)»
de Printful (id 804), con meses, días y fiestas en español y códigos QR a los episodios.

Uso:
    python scripts/calendario.py --imagenes assets/calendario-2027 --salida dist/calendario-2027
    python scripts/calendario.py --mes 12 --imagen-mes ruta/ilustracion.png   # solo un mes

Ilustración de cada mes: la que `scripts/arte-2027.json` asigna a ese mes (campo «mes») si está en
--imagenes; si no, el archivo que empiece por 01-…12- (jpg o png). La portada: el arte final de la
entrada «portada» de arte-2027.json (solo se recorta, sin dibujar encima); si no está, 00-portada.*.
Las que falten se dejan con fondo liso para poder revisar el diseño.

La ilustración ocupa la página completa: cubre la línea de corte sin reducirse, y el sangrado se
rellena en espejo de sus bordes (ver composicion.py). Encima, abajo, un panel crema con la
cuadrícula, lo más bajo posible y sin tapar el arte esencial: cada mes elige su disposición (última
semana en celdas partidas «23/30», ilustración subida unos px; ver `elegir_disposicion`). Bajo el
panel, hasta el corte y el sangrado, asoma la ilustración. El encabezado (título, «Escanea…» y
DOM…SÁB) es el mismo en los 12 meses.
"""

from __future__ import annotations

import argparse
import calendar
import json
import math
from dataclasses import dataclass, replace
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

# Panel crema de la cuadrícula, opaco (el texto pequeño necesita fondo limpio), con las cuatro
# esquinas redondeadas. Su borde superior depende de las filas del mes (ver `geometria`).
PANEL_X = (269, 3503)
RADIO_PANEL = 48

X0, X1 = SEGURO[0] + 10, SEGURO[2] - 10
# La última fila acaba a 0.5″ de la línea de corte inferior (≈ 5176), igual en los 12 meses: que
# no quede «al filo» del corte (petición del cliente).
MARGEN_INFERIOR = 150
Y_FIN_REJILLA = CORTE[3] - 1 - MARGEN_INFERIOR
# El panel termina poco después de la última fila, con el mismo acolchado que a los lados (30 px):
# debajo, hasta el corte y el sangrado, se ve la ilustración (cliente: «que abajo no esté blanco:
# que aparezca el diseño mismo del ilustrador»).
ACOLCHADO_PANEL = X0 - PANEL_X[0]
Y_FIN_PANEL = Y_FIN_REJILLA + ACOLCHADO_PANEL
TRANSICION_BAJO_PANEL = 64  # px de fundido, junto al panel, hacia lo que asoma debajo (ver `mascara_bajo_panel`)

# Encabezado, idéntico en los 12 meses: título y, en la misma línea, el pie «Escanea…»; debajo
# DOM…SÁB. Ajustado (104 px) para que el panel tape lo menos posible en los meses justos (mayo).
TAM_TITULO = 58  # ≈ 14 pt
TAM_CABECERA = 28
TAM_PIE = 28  # ≈ 6.7 pt
MARGEN_SUP = 12
ALTO_MAYUS_TITULO = round(TAM_TITULO * 0.73)
SEP_TITULO_CABECERA = 28  # de la línea base del título al centro de DOM…SÁB
SEP_CABECERA_LINEA = 16
SEP_LINEA_REJILLA = 6
ENCABEZADO = MARGEN_SUP + ALTO_MAYUS_TITULO + SEP_TITULO_CABECERA + SEP_CABECERA_LINEA + SEP_LINEA_REJILLA

# QR a 5 px por módulo y 2 módulos de zona de silencio en blanco. Con URLs de Spotify (versión 4,
# 33 módulos) el símbolo mide 165 px y, con la zona de silencio, 185 px (0.62″). Fija el alto de fila.
PX_MODULO = 5
ZONA_SILENCIO = 2
LADO_QR = (33 + 2 * ZONA_SILENCIO) * PX_MODULO
MARGEN_QR = 3
ALTO_FILA = LADO_QR + 2 * MARGEN_QR  # 191 px (0.64″)
RELLENO_CELDA = 8
TAM_ICONO = 30  # audífonos, a la izquierda del QR
TAM_ETIQUETA = (30, 29, 28, 27)  # px a 300 DPI; 27 px ≈ 6.5 pt
TAM_ETIQUETA_MIN = TAM_ETIQUETA[-1]
TAM_NUMERO = 44
TAM_NUMERO_PARTIDA = 36
MAX_LINEAS_CON_QR = 4  # columna estrecha a la izquierda del QR
MAX_LINEAS_SIN_QR = 3
MAX_LINEAS_PARTIDA = 2
# Celda partida con QR en los dos días: números y etiquetas arriba, los dos QR debajo, lado a lado.
ALTO_FILA_DOBLE = RELLENO_CELDA + 2 * round(TAM_ETIQUETA[0] * 1.18) + 4 + LADO_QR + MARGEN_QR

HOLGURA_ARTE = 8  # px mínimos entre el final del arte esencial y el panel
SOLAPE_VELO = 3  # px que el panel empieza por encima del borde del velo del artista (su antialias)
RESPIRO_ARRIBA = 0.012  # al subir la ilustración, aire mínimo sobre su arte esencial (fracción del corte, ≈ 61 px)


@dataclass(frozen=True)
class Disposicion:
    """Cómo se compone un mes para que el panel no tape el arte (de menos a más intrusivo)."""

    partir: bool = False  # la última semana va en celdas partidas «23/30» con la anterior
    desplazamiento: int = 0  # px que sube la ilustración (misma escala)


NORMAL = Disposicion()


@dataclass(frozen=True)
class Geometria:
    """Posiciones verticales del panel de un mes."""

    altos: tuple[float, ...]  # alto de cada fila
    panel: tuple[int, int, int, int]
    y_titulo: int  # línea base del título
    y_cabecera: int  # centro de DOM…SÁB
    y_rejilla: int
    y_fin_rejilla: int
    a_lo_ancho: bool = False  # panel de lado a lado y con esquinas rectas (tapa el velo del artista)

    @property
    def filas(self) -> int:
        return len(self.altos)

    def y_fila(self, i: int) -> float:
        return self.y_rejilla + sum(self.altos[:i])

    @property
    def fraccion_corte(self) -> float:
        """Alto del panel dentro del corte, como fracción del alto del corte."""
        return (CORTE[3] - self.panel[1]) / (CORTE[3] - CORTE[1])


@cache
def geometria(altos: tuple[float, ...], tope: float | None = None, a_lo_ancho: bool = False) -> Geometria:
    """Panel pegado abajo con filas de `altos`. Si `tope` (fin de una ilustración casi cuadrada o
    borde del velo del artista) queda por encima, el panel sube hasta él y las filas crecen, para no
    dejar hueco entre ambos. `a_lo_ancho`: el panel va de lado a lado de la página, sin redondear."""
    arriba = Y_FIN_REJILLA - sum(altos) - ENCABEZADO
    if tope is not None and tope < arriba:
        arriba = math.ceil(tope)
        k = (Y_FIN_REJILLA - arriba - ENCABEZADO) / sum(altos)
        altos = tuple(a * k for a in altos)
    arriba = math.floor(arriba)
    y_rejilla = arriba + ENCABEZADO
    y_titulo = arriba + MARGEN_SUP + ALTO_MAYUS_TITULO
    y_cabecera = y_titulo + SEP_TITULO_CABECERA
    altos = tuple(a * (Y_FIN_REJILLA - y_rejilla) / sum(altos) for a in altos)
    x0, x1 = (0, ANCHO) if a_lo_ancho else PANEL_X
    return Geometria(altos, (x0, arriba, x1, Y_FIN_PANEL), y_titulo, y_cabecera, y_rejilla, Y_FIN_REJILLA, a_lo_ancho)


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
class MaquetaDia:
    """Dónde va cada cosa de un día: en su celda o en su mitad de una celda partida (`zona`)."""

    zona: Caja
    numero: Caja
    qr: Caja | None
    leyenda: Caja | None  # audífonos
    etiqueta: Caja | None
    lineas: list[str]
    lineas_nota: int
    tamano_etiqueta: int
    cabe: bool


MaquetaCelda = MaquetaDia


@dataclass
class MaquetaPartida:
    """Celda partida «23/30»: dos días de la misma columna en una sola celda."""

    dias: tuple[MaquetaDia, MaquetaDia]
    separador: tuple[float, float, float, float]

    @property
    def cabe(self) -> bool:
        return all(d.cabe for d in self.dias)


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


def _texto_etiqueta(
    fiesta: Fiesta, ancho: float, alto_disponible: float, max_lineas: int, tamanos: tuple[int, ...]
) -> tuple[list[str], int, int, float, bool]:
    """Etiqueta (y nota) partida en líneas con el mayor tamaño de `tamanos` que cabe."""
    for tamano in tamanos:
        f, f_nota = fuente(estilo_etiqueta(fiesta.rango), tamano), fuente("texto_cursiva", tamano)
        lineas = partir_lineas(fiesta.etiqueta, ancho, f)
        nota = partir_lineas(fiesta.nota, ancho, f_nota) if fiesta.nota else []
        alto = interlineado(tamano) * (len(lineas) + len(nota))
        cabe = (
            alto <= alto_disponible
            and len(lineas) + len(nota) <= max_lineas
            and all(f.getlength(linea) <= ancho for linea in lineas)
            and all(f_nota.getlength(linea) <= ancho for linea in nota)
        )
        if cabe:
            break
    return lineas + nota, len(nota), tamano, alto, cabe


def maquetar_celda(celda: Caja, fiesta: Fiesta | None, tamanos: tuple[int, ...] = TAM_ETIQUETA) -> MaquetaDia:
    """Coloca número, QR, audífonos y etiqueta dentro de la celda.

    Con QR: el QR a la derecha, los audífonos a su izquierda a la altura del número, y número y
    etiqueta en la columna de la izquierda. Sin QR: la etiqueta a todo el ancho bajo el número.
    Prueba los tamaños de letra de mayor a menor y se queda con el primero que cabe.
    """
    p = RELLENO_CELDA
    f_num = fuente("numero", TAM_NUMERO)
    alto_num = f_num.getbbox("28")[3]
    numero = Caja(celda.x0 + p + 2, celda.y0 + p, celda.x0 + p + 2 + f_num.getlength("28"), celda.y0 + p + alto_num)
    if fiesta is None:
        return MaquetaDia(celda, numero, None, None, None, [], 0, 0, True)

    qr = leyenda = None
    x_fin_texto = celda.x1 - p
    max_lineas = MAX_LINEAS_SIN_QR
    if fiesta.qr:
        lado = lado_qr(fiesta.url)
        qr = Caja(celda.x1 - MARGEN_QR - lado, celda.y0 + MARGEN_QR, celda.x1 - MARGEN_QR, celda.y0 + MARGEN_QR + lado)
        y_icono = celda.y0 + p + 4
        leyenda = Caja(qr.x0 - 4 - TAM_ICONO, y_icono, qr.x0 - 4, y_icono + TAM_ICONO)
        x_fin_texto = qr.x0 - 7
        max_lineas = MAX_LINEAS_CON_QR
    y_texto = max(numero.y1, leyenda.y1 if leyenda else 0) + 6
    ancho = x_fin_texto - (celda.x0 + p)
    lineas, n_nota, tamano, alto, cabe = _texto_etiqueta(fiesta, ancho, celda.y1 - p - y_texto, max_lineas, tamanos)
    etiqueta = Caja(celda.x0 + p, y_texto, x_fin_texto, y_texto + alto)
    return MaquetaDia(celda, numero, qr, leyenda, etiqueta, lineas, n_nota, tamano, cabe)


def _junto_al_numero(
    zona: Caja, mitad: Caja, x_fin_texto: float, fiesta: Fiesta | None, tamanos: tuple[int, ...]
) -> MaquetaDia:
    """Día de una celda partida: número arriba a la izquierda de `zona` y etiqueta a su derecha."""
    f_num = fuente("numero", TAM_NUMERO_PARTIDA)
    numero = Caja(zona.x0, zona.y0, zona.x0 + f_num.getlength("28"), zona.y0 + f_num.getbbox("28")[3])
    if fiesta is None:
        return MaquetaDia(mitad, numero, None, None, None, [], 0, 0, True)
    x_texto = numero.x1 + 8
    lineas, n_nota, tamano, alto, cabe = _texto_etiqueta(
        fiesta, x_fin_texto - x_texto, zona.y1 - zona.y0, MAX_LINEAS_PARTIDA, tamanos
    )
    etiqueta = Caja(x_texto, zona.y0, x_fin_texto, zona.y0 + alto)
    return MaquetaDia(mitad, numero, None, None, etiqueta, lineas, n_nota, tamano, cabe)


def maquetar_partida(
    celda: Caja, fiestas_dias: tuple[Fiesta | None, Fiesta | None], tamanos: tuple[int, ...] = TAM_ETIQUETA
) -> MaquetaPartida:
    """Celda partida: el primer día en la mitad de arriba y el segundo en la de abajo.

    Si uno de los dos tiene QR, el QR ocupa la derecha (como en una celda normal) y los audífonos
    van junto a él a la altura del número de su día. Si los dos tienen QR, la celda se parte en
    vertical: cada mitad lleva su número, su etiqueta y, debajo, su QR (fila más alta).
    """
    p = RELLENO_CELDA
    con_qr = [f is not None and f.qr for f in fiestas_dias]
    if all(con_qr):
        xm = (celda.x0 + celda.x1) / 2
        dias = []
        for fiesta, mitad in zip(
            fiestas_dias, (Caja(celda.x0, celda.y0, xm, celda.y1), Caja(xm, celda.y0, celda.x1, celda.y1)), strict=True
        ):
            lado = lado_qr(fiesta.url)
            qr = Caja(
                mitad.x1 - MARGEN_QR - lado, mitad.y1 - MARGEN_QR - lado, mitad.x1 - MARGEN_QR, mitad.y1 - MARGEN_QR
            )
            zona = Caja(mitad.x0 + p, mitad.y0 + p, mitad.x1 - p, qr.y0 - 4)
            d = _junto_al_numero(zona, mitad, zona.x1, fiesta, tamanos)
            d.qr = qr
            d.leyenda = Caja(qr.x0 - 3 - TAM_ICONO, qr.y0 + 2, qr.x0 - 3, qr.y0 + 2 + TAM_ICONO)
            dias.append(d)
        return MaquetaPartida((dias[0], dias[1]), (xm, celda.y0 + p, xm, celda.y1 - p))

    ym = (celda.y0 + celda.y1) / 2
    qr = None
    x_fin = celda.x1 - p
    if any(con_qr):
        lado = lado_qr(next(f.url for f in fiestas_dias if f is not None and f.qr))
        qr = Caja(celda.x1 - MARGEN_QR - lado, celda.y0 + MARGEN_QR, celda.x1 - MARGEN_QR, celda.y0 + MARGEN_QR + lado)
        x_fin = qr.x0 - 7
    dias = []
    mitades = (Caja(celda.x0, celda.y0, celda.x1, ym), Caja(celda.x0, ym, celda.x1, celda.y1))
    for i, (fiesta, mitad) in enumerate(zip(fiestas_dias, mitades, strict=True)):
        zona = Caja(celda.x0 + p, mitad.y0 + (p if i == 0 else 5), x_fin, mitad.y1 - (5 if i == 0 else p))
        leyenda = None
        x_fin_texto = x_fin
        if con_qr[i]:
            leyenda = Caja(qr.x0 - 4 - TAM_ICONO, zona.y0 + 2, qr.x0 - 4, zona.y0 + 2 + TAM_ICONO)
            x_fin_texto = leyenda.x0 - 6
        d = _junto_al_numero(zona, mitad, x_fin_texto, fiesta, tamanos)
        if con_qr[i]:
            d.qr, d.leyenda = qr, leyenda
        dias.append(d)
    return MaquetaPartida((dias[0], dias[1]), (celda.x0 + p, ym, x_fin + 3, ym))


# ---------------------------------------------------------------- disposición del mes


def semanas_dispuestas(
    anio: int, mes: int, partir: bool = False, empieza_domingo: bool = True
) -> list[list[tuple[int, ...]]]:
    """Filas de la cuadrícula: () celda vacía, (día,) o (día, día + 7) si la celda va partida."""
    filas = [[(d,) if d else () for d in s] for s in semanas(anio, mes, empieza_domingo)]
    if partir and len(filas) > 1:
        ultima = filas.pop()
        for c, dias in enumerate(ultima):
            if dias:
                filas[-1][c] += dias
    return filas


def _doble_qr(anio: int, mes: int, dias: tuple[int, ...], fiestas: dict[date, Fiesta]) -> bool:
    return len(dias) == 2 and all((f := fiestas.get(date(anio, mes, d))) is not None and f.qr for d in dias)


def geometria_mes(
    anio: int,
    mes: int,
    fiestas: dict[date, Fiesta],
    disposicion: Disposicion = NORMAL,
    empieza_domingo: bool = True,
    tope: float | None = None,
    a_lo_ancho: bool = False,
) -> Geometria:
    filas = semanas_dispuestas(anio, mes, disposicion.partir, empieza_domingo)
    altos = tuple(
        ALTO_FILA_DOBLE if any(_doble_qr(anio, mes, dias, fiestas) for dias in fila) else ALTO_FILA for fila in filas
    )
    return geometria(altos, tope, a_lo_ancho)


def celdas(filas: list[list[tuple[int, ...]]], g: Geometria) -> list[tuple[tuple[int, ...], Caja]]:
    ancho = (X1 - X0) / 7
    return [
        (dias, Caja(X0 + c * ancho, g.y_fila(f), X0 + (c + 1) * ancho, g.y_fila(f) + g.altos[f]))
        for f, fila in enumerate(filas)
        for c, dias in enumerate(fila)
    ]


def celdas_mes(
    anio: int,
    mes: int,
    fiestas: dict[date, Fiesta],
    disposicion: Disposicion = NORMAL,
    empieza_domingo: bool = True,
    tope: float | None = None,
) -> list[tuple[tuple[int, ...], Caja]]:
    filas = semanas_dispuestas(anio, mes, disposicion.partir, empieza_domingo)
    return celdas(filas, geometria_mes(anio, mes, fiestas, disposicion, empieza_domingo, tope))


def tamano_etiqueta_mes(anio: int, mes: int, fiestas: dict[date, Fiesta], empieza_domingo: bool = True) -> int:
    """Mayor tamaño de etiqueta con el que caben todas las fiestas del mes (mismo tamaño en toda la página)."""
    lista = [
        (date(anio, mes, d[0]), c) for d, c in celdas_mes(anio, mes, fiestas, empieza_domingo=empieza_domingo) if d
    ]
    for tamano in TAM_ETIQUETA:
        if all(maquetar_celda(c, fiestas.get(d), (tamano,)).cabe for d, c in lista):
            return tamano
    return TAM_ETIQUETA_MIN


def tamano_etiqueta_anio(anio: int, fiestas: dict[date, Fiesta], empieza_domingo: bool = True) -> int:
    """El mismo tamaño en las 12 páginas: el del mes más apretado."""
    return min(tamano_etiqueta_mes(anio, mes, fiestas, empieza_domingo) for mes in range(1, 13))


@dataclass(frozen=True)
class Eleccion:
    disposicion: Disposicion
    geometria: Geometria
    deficit: float  # px de arte esencial (hasta fin_arte) que quedan bajo el panel; 0 si ninguno
    tope: float | None = None  # fin de una casi cuadrada o borde del velo: el panel sube hasta ahí


def evaluar_disposicion(
    anio: int,
    mes: int,
    fiestas: dict[date, Fiesta],
    disposicion: Disposicion,
    col: Colocacion | None,
    empieza_domingo: bool = True,
) -> Eleccion:
    """Geometría del mes con esa disposición y cuánto arte esencial taparía (`col` sin subir).

    Si la ilustración trae velo, el panel empieza `SOLAPE_VELO` px sobre su borde y va de lado a
    lado: así no asoma nada del velo; lo esencial es lo de encima del velo."""
    tope = col.y + col.alto if col is not None and col.modo == composicion.ARRIBA else None
    velo = col is not None and col.velo is not None
    if velo:
        tope = math.floor(col.y_velo - disposicion.desplazamiento) - SOLAPE_VELO
    g = geometria_mes(anio, mes, fiestas, disposicion, empieza_domingo, tope, a_lo_ancho=velo)
    if col is None:
        deficit = 0.0
    elif velo:
        deficit = max(0.0, col.y_fin_arte - col.y_velo)
    else:
        deficit = max(0.0, col.y_fin_arte - disposicion.desplazamiento - g.panel[1])
    return Eleccion(disposicion, g, deficit, tope)


def caben_partidas(
    anio: int, mes: int, fiestas: dict[date, Fiesta], disposicion: Disposicion, empieza_domingo: bool = True
) -> bool:
    """En cada celda partida caben los dos números y sus etiquetas (≥ 6.5 pt) y sus QR."""
    for dias, celda in celdas_mes(anio, mes, fiestas, disposicion, empieza_domingo):
        if len(dias) == 2:
            fs = (fiestas.get(date(anio, mes, dias[0])), fiestas.get(date(anio, mes, dias[1])))
            if not maquetar_partida(celda, fs).cabe:
                return False
    return True


def elegir_disposicion(
    anio: int, mes: int, fiestas: dict[date, Fiesta], col: Colocacion | None, empieza_domingo: bool = True
) -> Eleccion:
    """La disposición menos intrusiva con la que el panel no tapa el arte esencial (hasta `fin_arte`).

    Con velo del artista: 6 filas normales (o las que tenga el mes), con el panel desde el velo.
    Si no, por orden: tal cual; subiendo la ilustración lo justo (sin pasar de
    `desplazamiento_maximo`; el cliente prefiere «subir todo»); la última semana en celdas partidas
    (solo si en ellas cabe todo), tal cual y luego subiendo. El encabezado no cambia nunca: es el
    mismo en los 12 meses. Si nada basta, la que menos tapa (y `deficit` dice cuánto).
    """
    base = NORMAL
    if col is None or col.velo is not None:
        return evaluar_disposicion(anio, mes, fiestas, base, col, empieza_domingo)
    candidatas = [base]
    if len(semanas(anio, mes, empieza_domingo)) > 4:
        candidatas.append(Disposicion(partir=True))
    candidatas = [d for d in candidatas if caben_partidas(anio, mes, fiestas, d, empieza_domingo)]
    maximo = composicion.desplazamiento_maximo(col, CORTE, RESPIRO_ARRIBA)
    holgura = HOLGURA_ARTE if col.holgura is None else col.holgura
    for d in candidatas:
        for subir in (False, True):
            e = evaluar_disposicion(anio, mes, fiestas, d, col, empieza_domingo)
            falta = math.ceil(col.y_fin_arte + holgura - e.geometria.panel[1])
            if falta <= 0:
                return e
            if subir and falta <= maximo:
                return evaluar_disposicion(anio, mes, fiestas, replace(d, desplazamiento=falta), col, empieza_domingo)
    opciones = [
        evaluar_disposicion(anio, mes, fiestas, replace(d, desplazamiento=maximo), col, empieza_domingo)
        for d in candidatas
    ]
    return min(opciones, key=lambda e: e.deficit)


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


def colocacion_de(arte: composicion.Arte | None) -> Colocacion | None:
    """Colocación de una ilustración a partir de su configuración (sin abrir el archivo)."""
    if arte is None or arte.tamano is None:
        return None
    return composicion.colocar_arte(arte.tamano, arte, CORTE)


def fondo_y_disposicion(
    anio: int,
    mes: int,
    imagen: Path | None,
    fiestas: dict[date, Fiesta],
    empieza_domingo: bool = True,
    arte: composicion.Arte | None = None,
    disposicion: Disposicion | None = None,
) -> tuple[Image.Image, Eleccion]:
    """Ilustración a página completa (sangrado en espejo) y la disposición del mes.

    Sin imagen, fondo liso; si hay configuración de arte con su tamaño, la disposición es la misma
    que con la imagen (sirve para revisar y probar sin los archivos de arte)."""
    if imagen is None:
        col = colocacion_de(arte)
        pagina = Image.new("RGB", (ANCHO, ALTO), CREMA_VACIA)
    else:
        arte = arte or composicion.ARTE_POR_DEFECTO
        img = composicion.abrir_arte(imagen, arte)
        col = composicion.colocar_arte(img.size, arte, CORTE)
    if disposicion is None:
        e = elegir_disposicion(anio, mes, fiestas, col, empieza_domingo)
    else:
        e = evaluar_disposicion(anio, mes, fiestas, disposicion, col, empieza_domingo)
    if imagen is not None:
        d = e.disposicion.desplazamiento
        pagina, _ = composicion.componer(img, arte, (ANCHO, ALTO), CORTE, d)
        baja = composicion.franja_bajo_panel(img, arte, (ANCHO, ALTO), CORTE, d)
        if baja is not None:
            pagina.paste(baja, (0, 0), mascara_bajo_panel())
    return pagina, e


@cache
def mascara_bajo_panel() -> Image.Image:
    """Opaca desde el borde inferior del panel hacia abajo. Encima, en las franjas laterales junto al
    panel, una rampa de `TRANSICION_BAJO_PANEL` px funde las dos versiones de la ilustración sin costura."""
    mascara = Image.new("L", (ANCHO, ALTO), 0)
    y0 = Y_FIN_PANEL + 1 - TRANSICION_BAJO_PANEL
    for y in range(y0, Y_FIN_PANEL + 1):
        mascara.paste(round(255 * (y - y0 + 1) / (TRANSICION_BAJO_PANEL + 1)), (0, y, ANCHO, y + 1))
    mascara.paste(255, (0, Y_FIN_PANEL + 1, ANCHO, ALTO))
    return mascara


def _panel(pagina: Image.Image, g: Geometria) -> None:
    if g.a_lo_ancho:  # tapa el velo del artista: sin esquinas redondeadas por las que asome
        ImageDraw.Draw(pagina).rectangle(g.panel, fill=CREMA)
        return
    ImageDraw.Draw(pagina).rounded_rectangle(g.panel, radius=RADIO_PANEL, fill=CREMA)


def _pie(pagina: Image.Image, draw: ImageDraw.ImageDraw, x_der: float, y_base: float) -> float:
    """Audífonos y «Escanea…» terminando en `x_der`; devuelve dónde empieza (el icono)."""
    f = fuente("texto_cursiva", TAM_PIE)
    draw.text((x_der, y_base), PIE, font=f, fill=MARRON, anchor="rs")
    x_icono = round(x_der - f.getlength(PIE) - 10 - TAM_ICONO)
    icono = icono_audifonos(TAM_ICONO)
    pagina.paste(icono, (x_icono, round(y_base - TAM_ICONO + 3)), icono)
    return x_icono


def ancho_pie() -> float:
    return fuente("texto_cursiva", TAM_PIE).getlength(PIE) + 10 + TAM_ICONO


def _texto_titulo(draw: ImageDraw.ImageDraw, x: float, y_base: float, anio: int, mes: int) -> float:
    f_mes, f_anio = fuente("titulo", TAM_TITULO), fuente("anio", TAM_TITULO)
    nombre, cifra = MESES[mes - 1], f"  {anio}"
    draw.text((x, y_base), nombre, font=f_mes, fill=MARRON, anchor="ls")
    x += f_mes.getlength(nombre)
    draw.text((x, y_base), cifra, font=f_anio, fill=DORADO, anchor="ls")
    return x + f_anio.getlength(cifra)


def ancho_titulo(anio: int, mes: int) -> float:
    return fuente("titulo", TAM_TITULO).getlength(MESES[mes - 1]) + fuente("anio", TAM_TITULO).getlength(f"  {anio}")


def _titulo(pagina: Image.Image, draw: ImageDraw.ImageDraw, anio: int, mes: int, g: Geometria) -> None:
    """Título a la izquierda y, en la misma línea, el pie «Escanea…» a la derecha."""
    x_fin = _texto_titulo(draw, X0 + 6, g.y_titulo, anio, mes)
    x_pie = _pie(pagina, draw, X1 - 6, g.y_titulo)
    y_linea = g.y_titulo - round(TAM_TITULO * 0.3)
    draw.line([(x_fin + 40, y_linea), (x_pie - 40, y_linea)], fill=DORADO, width=4)


def _cabecera(draw: ImageDraw.ImageDraw, empieza_domingo: bool, g: Geometria) -> None:
    nombres = DIAS_DOMINGO if empieza_domingo else DIAS_LUNES
    ancho = (X1 - X0) / 7
    f = fuente("cabecera", TAM_CABECERA)
    for i, nombre in enumerate(nombres):
        color = TURQUESA if nombre == "Dom" else MARRON
        draw.text((X0 + ancho * i + ancho / 2, g.y_cabecera), nombre.upper(), font=f, fill=color, anchor="mm")
    y = g.y_rejilla - SEP_LINEA_REJILLA + 1
    draw.line([(X0, y), (X1, y)], fill=DORADO, width=3)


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


def _dibujar_dia(
    pagina: Image.Image, draw: ImageDraw.ImageDraw, d: date, m: MaquetaDia, fiesta: Fiesta | None, tam_numero: int
) -> None:
    solemne = fiesta is not None and fiesta.rango == "S"
    if solemne:
        z = m.zona
        draw.rectangle((z.x0 + 2, z.y0 + 2, z.x1 - 2, z.y1 - 2), fill=CREMA_SOLEMNIDAD)
        draw.rectangle((z.x0 + 2, z.y0 + 2, z.x1 - 2, z.y0 + 7), fill=DORADO)
    color_num = OCRE_OSCURO if solemne else TURQUESA if d.weekday() == 6 else MARRON
    draw.text((m.numero.x0, m.numero.y0), str(d.day), font=fuente("numero", tam_numero), fill=color_num, anchor="la")
    if fiesta is None:
        return
    if m.qr is not None:
        pagina.paste(imagen_qr(fiesta.url), (round(m.qr.x0), round(m.qr.y0)))
        icono = icono_audifonos(round(m.leyenda.y1 - m.leyenda.y0))
        pagina.paste(icono, (round(m.leyenda.x0), round(m.leyenda.y0)), icono)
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


def _fondo_domingo(draw: ImageDraw.ImageDraw, d: date, celda: Caja, solemne: bool) -> None:
    if d.weekday() == 6 and not solemne:
        draw.rectangle((celda.x0, celda.y0, celda.x1, celda.y1), fill=CREMA_DOMINGO)


def _dibujar_celda(
    pagina: Image.Image, draw: ImageDraw.ImageDraw, d: date, celda: Caja, fiesta: Fiesta | None, tamano: int
) -> None:
    _fondo_domingo(draw, d, celda, fiesta is not None and fiesta.rango == "S")
    _dibujar_dia(pagina, draw, d, maquetar_celda(celda, fiesta, (tamano,)), fiesta, TAM_NUMERO)


def _dibujar_partida(
    pagina: Image.Image,
    draw: ImageDraw.ImageDraw,
    dias: tuple[date, date],
    celda: Caja,
    fiestas: dict[date, Fiesta],
    tamano: int,
) -> None:
    tamanos = tuple(t for t in TAM_ETIQUETA if t <= tamano)
    fs = (fiestas.get(dias[0]), fiestas.get(dias[1]))
    m = maquetar_partida(celda, fs, tamanos)
    _fondo_domingo(draw, dias[0], celda, False)
    for d, md, f in zip(dias, m.dias, fs, strict=True):
        _dibujar_dia(pagina, draw, d, md, f, TAM_NUMERO_PARTIDA)
    x0, y0, x1, y1 = m.separador
    draw.line([(x0, y0), (x1, y1)], fill=LINEA, width=3)


def pagina_mes(
    anio: int,
    mes: int,
    imagen: Path | None,
    fiestas: dict[date, Fiesta],
    empieza_domingo: bool = True,
    tamano_etiqueta: int | None = None,
    arte: composicion.Arte | None = None,
    disposicion: Disposicion | None = None,
) -> Image.Image:
    pagina, e = fondo_y_disposicion(anio, mes, imagen, fiestas, empieza_domingo, arte, disposicion)
    g = e.geometria
    _panel(pagina, g)
    draw = ImageDraw.Draw(pagina)
    _titulo(pagina, draw, anio, mes, g)
    _cabecera(draw, empieza_domingo, g)

    tamano = tamano_etiqueta or tamano_etiqueta_anio(anio, fiestas, empieza_domingo)
    lista = celdas(semanas_dispuestas(anio, mes, e.disposicion.partir, empieza_domingo), g)
    for dias, celda in lista:
        if not dias:
            draw.rectangle((celda.x0, celda.y0, celda.x1, celda.y1), fill=CREMA_VACIA)
        elif len(dias) == 1:
            d = date(anio, mes, dias[0])
            _dibujar_celda(pagina, draw, d, celda, fiestas.get(d), tamano)
        else:
            _dibujar_partida(pagina, draw, (date(anio, mes, dias[0]), date(anio, mes, dias[1])), celda, fiestas, tamano)
    for _dias, celda in lista:
        draw.rectangle((celda.x0, celda.y0, celda.x1, celda.y1), outline=LINEA, width=3)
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


LIMITE_PNG = 29 * 1024 * 1024  # bytes; por debajo del máximo que admite la subida a Printful


def guardar_png(pagina: Image.Image, ruta: Path, limite: int = LIMITE_PNG) -> int:
    """Guarda a 300 DPI; si pasa de `limite`, vuelve a guardar con la máxima compresión sin
    pérdida (más lento). Devuelve el tamaño final en bytes."""
    pagina.save(ruta, dpi=(300, 300))
    if ruta.stat().st_size > limite:
        pagina.save(ruta, dpi=(300, 300), optimize=True, compress_level=9)
    return ruta.stat().st_size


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
        col = (
            composicion.colocar_arte(Image.open(img).size, arte or composicion.ARTE_POR_DEFECTO, CORTE) if img else None
        )
        e = elegir_disposicion(args.anio, mes, fiestas, col, empieza_domingo)
        d, g = e.disposicion, e.geometria
        print(
            f"  {nombre}: {g.filas} filas, panel {g.fraccion_corte:.1%} del corte"
            + (", celdas partidas" if d.partir else "")
            + (", panel de lado a lado sobre el velo" if g.a_lo_ancho else "")
            + (f", ilustración subida {d.desplazamiento} px" if d.desplazamiento else "")
            + (f" ⚠ tapa {e.deficit:.0f} px de arte esencial" if e.deficit else "")
        )

    for nombre, pagina in paginas:
        bytes_ = guardar_png(pagina, args.salida / f"{nombre}.png")
        aviso = " ⚠ pasa de 29 MB" if bytes_ > LIMITE_PNG else ""
        print(f"✔ {nombre}.png ({bytes_ / 1024**2:.1f} MB){aviso}")

    if args.vista_previa:
        miniatura = (377, 525)
        hoja = Image.new("RGB", (miniatura[0] * 7, miniatura[1] * 2), "white")
        for i, (_, pagina) in enumerate(paginas):
            hoja.paste(pagina.resize(miniatura), ((i % 7) * miniatura[0], (i // 7) * miniatura[1]))
        hoja.save(args.salida / "vista-previa.jpg", quality=85)
        print("✔ vista-previa.jpg")


if __name__ == "__main__":
    main()
