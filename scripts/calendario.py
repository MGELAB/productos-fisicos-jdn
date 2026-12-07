"""Genera las 13 páginas del calendario 2027 para el producto «Wall Calendar (blank)»
de Printful (id 804), con meses, días y fiestas en español y códigos QR a los episodios.

Uso:
    python scripts/calendario.py --imagenes assets/calendario-2027 --salida dist/calendario-2027
    python scripts/calendario.py --mes 12 --imagen-mes ruta/ilustracion.png   # solo un mes

Imágenes esperadas en --imagenes: 00-portada.*, 01-enero.*, 02-febrero.*, … 12-diciembre.*
(jpg o png). Las que falten se dejan con fondo liso para poder revisar el diseño.

Cada ilustración cubre la página entera (con sangrado) y la cuadrícula va encima de la
mitad inferior, sobre un panel crema semitransparente.
"""

from __future__ import annotations

import argparse
import calendar
import json
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache
from pathlib import Path

import segno
from PIL import Image, ImageDraw, ImageFont, ImageOps

# Medidas de la plantilla oficial de Printful (3772 × 5250 px a 300 DPI).
ANCHO, ALTO = 3772, 5250
# Línea de corte del 11″×17″, centrada (la más estrecha de los dos tamaños):
# nada importante fuera de este margen.
SEGURO = (289, 281, 3483, 5090)
ZONA_CUADRICULA = (289, 2560, 3483, 5090)
# El panel crema sobresale un poco de la zona segura (sigue dentro del corte de 11″×17″).
PANEL = (269, 2535, 3503, 5115)
RADIO_PANEL = 56
OPACIDAD_PANEL = 248  # de 255: apenas deja intuir la ilustración; el texto pequeño necesita fondo limpio

# Cuadrícula (todo dentro de ZONA_CUADRICULA).
MARGEN_X = 40
X0, X1 = ZONA_CUADRICULA[0] + MARGEN_X, ZONA_CUADRICULA[2] - MARGEN_X
Y_TITULO = 2585
Y_CABECERA = 2800
Y_REJILLA, Y_FIN_REJILLA = 2885, 4990
Y_PIE = 5040

# QR: 6 px por módulo (0.02″) y 3 módulos de zona de silencio sobre fondo blanco.
# Con URLs de Spotify (versión 4, 33 módulos) el símbolo mide 198 px (0.66″) y el recuadro 234 px.
PX_MODULO = 6
ZONA_SILENCIO = 3
RELLENO_CELDA = 16
TAM_ETIQUETA = (38, 36, 34, 32, 30, 29)  # px a 300 DPI; 29 px ≈ 7 pt reales
TAM_ETIQUETA_MIN = TAM_ETIQUETA[-1]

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

    Prueba los tamaños de letra de mayor a menor y se queda con el primero que cabe en 3 líneas.
    """
    p = RELLENO_CELDA
    f_num = fuente("numero", 68)
    alto_num = f_num.getbbox("28")[3]
    numero = Caja(celda.x0 + p + 4, celda.y0 + p, celda.x0 + p + 4 + f_num.getlength("28"), celda.y0 + p + alto_num)
    if fiesta is None:
        return MaquetaCelda(numero, None, None, None, [], 0, 0, True)

    qr = leyenda = None
    y_texto = numero.y1 + 14
    if fiesta.qr:
        lado = lado_qr(fiesta.url)
        qr = Caja(celda.x1 - p - lado, celda.y0 + p, celda.x1 - p, celda.y0 + p + lado)
        f_ley = fuente("texto_negrita", 30)
        alto_ley = f_ley.getbbox("Escucha")[3]
        ancho_ley = 30 + f_ley.getlength("Escucha")
        leyenda = Caja(numero.x0, qr.y1 - alto_ley - 4, numero.x0 + ancho_ley, qr.y1 - 4)
        y_texto = qr.y1 + 10

    ancho = celda.x1 - celda.x0 - 2 * p
    alto_disponible = celda.y1 - p - y_texto
    for tamano in tamanos:
        f = fuente(estilo_etiqueta(fiesta.rango), tamano)
        lineas = partir_lineas(fiesta.etiqueta, ancho, f)
        nota = partir_lineas(fiesta.nota, ancho, fuente("texto_cursiva", tamano)) if fiesta.nota else []
        alto = interlineado(tamano) * (len(lineas) + len(nota))
        cabe = (
            alto <= alto_disponible
            and len(lineas) + len(nota) <= 3
            and all(f.getlength(linea) <= ancho for linea in lineas)
        )
        if cabe:
            break
    etiqueta = Caja(celda.x0 + p, y_texto, celda.x1 - p, y_texto + alto)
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
    """Ilustración escalada tipo «cover» y centrada; fondo crema si no hay imagen."""
    if ruta is None:
        return Image.new("RGB", tamano, CREMA_VACIA)
    with Image.open(ruta) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            fondo = Image.new("RGBA", img.size, CREMA + (255,))
            img = Image.alpha_composite(fondo, img.convert("RGBA"))
        return ImageOps.fit(img.convert("RGB"), tamano, method=Image.Resampling.LANCZOS)


def _panel(pagina: Image.Image) -> Image.Image:
    capa = Image.new("RGBA", pagina.size, (0, 0, 0, 0))
    ImageDraw.Draw(capa).rounded_rectangle(PANEL, radius=RADIO_PANEL, fill=CREMA + (OPACIDAD_PANEL,))
    return Image.alpha_composite(pagina.convert("RGBA"), capa).convert("RGB")


def _titulo(draw: ImageDraw.ImageDraw, anio: int, mes: int) -> None:
    f_mes, f_anio = fuente("titulo", 150), fuente("anio", 150)
    nombre, cifra = MESES[mes - 1], f"  {anio}"
    ancho = f_mes.getlength(nombre) + f_anio.getlength(cifra)
    x = (X0 + X1) / 2 - ancho / 2
    draw.text((x, Y_TITULO), nombre, font=f_mes, fill=MARRON, anchor="la")
    draw.text((x + f_mes.getlength(nombre), Y_TITULO), cifra, font=f_anio, fill=DORADO, anchor="la")
    y_linea = Y_TITULO + 100
    draw.line([(X0 + 20, y_linea), (x - 60, y_linea)], fill=DORADO, width=4)
    draw.line([(x + ancho + 60, y_linea), (X1 - 20, y_linea)], fill=DORADO, width=4)


def _cabecera(draw: ImageDraw.ImageDraw, empieza_domingo: bool) -> None:
    nombres = DIAS_DOMINGO if empieza_domingo else DIAS_LUNES
    ancho = (X1 - X0) / 7
    f = fuente("cabecera", 46)
    for i, nombre in enumerate(nombres):
        color = TURQUESA if nombre == "Dom" else MARRON
        draw.text((X0 + ancho * i + ancho / 2, Y_CABECERA + 30), nombre.upper(), font=f, fill=color, anchor="mm")
    draw.line([(X0, Y_REJILLA - 12), (X1, Y_REJILLA - 12)], fill=DORADO, width=5)


def _icono_play(draw: ImageDraw.ImageDraw, caja: Caja) -> None:
    alto = caja.y1 - caja.y0
    lado = alto * 0.9
    y_medio = (caja.y0 + caja.y1) / 2
    draw.polygon(
        [(caja.x0, y_medio - lado / 2), (caja.x0, y_medio + lado / 2), (caja.x0 + lado * 0.85, y_medio)],
        fill=TURQUESA,
    )


def _dibujar_celda(
    pagina: Image.Image, draw: ImageDraw.ImageDraw, d: date, celda: Caja, fiesta: Fiesta | None, tamano: int
) -> None:
    m = maquetar_celda(celda, fiesta, (tamano,))
    solemne = fiesta is not None and fiesta.rango == "S"
    if d.weekday() == 6 and not solemne:
        draw.rectangle((celda.x0, celda.y0, celda.x1, celda.y1), fill=CREMA_DOMINGO)
    if solemne:
        draw.rectangle((celda.x0 + 2, celda.y0 + 2, celda.x1 - 2, celda.y1 - 2), fill=CREMA_SOLEMNIDAD)
        draw.rectangle((celda.x0 + 2, celda.y0 + 2, celda.x1 - 2, celda.y0 + 9), fill=DORADO)

    color_num = OCRE_OSCURO if solemne else TURQUESA if d.weekday() == 6 else MARRON
    draw.text((m.numero.x0, m.numero.y0), str(d.day), font=fuente("numero", 68), fill=color_num, anchor="la")
    if fiesta is None:
        return

    if m.qr is not None:
        qr = imagen_qr(fiesta.url)
        pagina.paste(qr, (round(m.qr.x0), round(m.qr.y0)))
        f_ley = fuente("texto_negrita", 30)
        _icono_play(draw, m.leyenda)
        draw.text((m.leyenda.x0 + 30, m.leyenda.y1), "Escucha", font=f_ley, fill=TURQUESA, anchor="ls")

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


def pagina_mes(
    anio: int,
    mes: int,
    imagen: Path | None,
    fiestas: dict[date, Fiesta],
    empieza_domingo: bool = True,
    tamano_etiqueta: int | None = None,
) -> Image.Image:
    pagina = _panel(cubrir(imagen))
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

    draw.text(((X0 + X1) / 2, Y_PIE), PIE, font=fuente("texto_cursiva", 36), fill=MARRON, anchor="mm")
    return pagina


def pagina_portada(anio: int, imagen: Path | None) -> Image.Image:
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--anio", type=int, default=2027)
    parser.add_argument("--imagenes", type=Path, default=Path("assets/calendario-2027"))
    parser.add_argument("--salida", type=Path, default=Path("dist/calendario-2027"))
    parser.add_argument("--fiestas", type=Path, default=Path(__file__).with_name("fiestas-2027.json"))
    parser.add_argument("--semana", choices=["domingo", "lunes"], default="domingo")
    parser.add_argument("--mes", type=int, choices=range(1, 13), help="genera solo este mes (sin portada)")
    parser.add_argument("--imagen-mes", type=Path, help="ilustración para --mes (si no, se busca en --imagenes)")
    parser.add_argument("--vista-previa", action="store_true", help="también guarda una hoja de contacto pequeña")
    args = parser.parse_args()

    args.salida.mkdir(parents=True, exist_ok=True)
    fiestas = cargar_fiestas(args.fiestas)
    empieza_domingo = args.semana == "domingo"

    paginas = []
    if args.mes is None:
        paginas.append(("00-portada", pagina_portada(args.anio, buscar_imagen(args.imagenes, "00"))))
    for mes in [args.mes] if args.mes else range(1, 13):
        nombre = f"{mes:02d}-{MESES[mes - 1].lower()}"
        img = args.imagen_mes if args.mes and args.imagen_mes else buscar_imagen(args.imagenes, f"{mes:02d}")
        paginas.append((nombre, pagina_mes(args.anio, mes, img, fiestas, empieza_domingo)))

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
