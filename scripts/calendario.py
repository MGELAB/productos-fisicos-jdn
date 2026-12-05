"""Genera las 13 páginas del calendario 2027 para el producto «Wall Calendar (blank)»
de Printful (id 804), con meses y días en español.

Uso:
    python scripts/calendario.py --imagenes assets/calendario-2027 --salida dist/calendario-2027

Imágenes esperadas en --imagenes: 00-portada.*, 01-enero.*, 02-febrero.*, … 12-diciembre.*
(jpg o png). Las que falten se dejan como recuadro gris para poder revisar el diseño.
"""

from __future__ import annotations

import argparse
import calendar
import json
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

# Medidas de la plantilla oficial de Printful (3772 × 5250 px a 300 DPI).
ANCHO, ALTO = 3772, 5250
# Línea de corte del 11″×17″, centrada (la más estrecha de los dos tamaños):
# nada importante fuera de este margen.
SEGURO = (289, 281, 3483, 5090)
ZONA_IMAGEN = (289, 281, 3483, 2488)
ZONA_CUADRICULA = (289, 2560, 3483, 5090)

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

FUENTE_TITULO = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FUENTE_TEXTO = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FUENTE_TEXTO_NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

COLOR_TEXTO = (40, 40, 40)
COLOR_LINEA = (200, 200, 200)
COLOR_DOMINGO = (150, 30, 40)
COLOR_FIESTA = (150, 30, 40)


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


def cargar_fiestas(anio: int, archivo: Path | None) -> dict[date, str]:
    """Fiestas móviles calculadas + fiestas fijas del JSON {"MM-DD": "Nombre"}."""
    fiestas = fiestas_moviles(anio)
    if archivo and archivo.exists():
        for clave, nombre in json.loads(archivo.read_text(encoding="utf-8")).items():
            if clave.startswith("_"):
                continue
            mes, dia = (int(x) for x in clave.split("-"))
            fiestas.setdefault(date(anio, mes, dia), nombre)
    return fiestas


def semanas(anio: int, mes: int, empieza_domingo: bool) -> list[list[int]]:
    """Semanas del mes; 0 = celda vacía."""
    primer_dia = calendar.SUNDAY if empieza_domingo else calendar.MONDAY
    return calendar.Calendar(firstweekday=primer_dia).monthdayscalendar(anio, mes)


def _fuente(ruta: str, tamano: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(ruta, tamano)


def _pegar_imagen(pagina: Image.Image, ruta: Path | None, caja: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = caja
    if ruta is None:
        ImageDraw.Draw(pagina).rectangle(caja, fill=(225, 225, 225))
        return
    with Image.open(ruta) as img:
        img = ImageOps.exif_transpose(img).convert("RGB")
        ajustada = ImageOps.fit(img, (x1 - x0, y1 - y0), method=Image.Resampling.LANCZOS)
    pagina.paste(ajustada, (x0, y0))


def _texto_ajustado(draw: ImageDraw.ImageDraw, texto: str, ancho_max: int, ruta: str, tamano: int):
    while tamano > 18:
        fuente = _fuente(ruta, tamano)
        if draw.textlength(texto, font=fuente) <= ancho_max:
            return fuente
        tamano -= 2
    return _fuente(ruta, tamano)


def pagina_mes(
    anio: int,
    mes: int,
    imagen: Path | None,
    fiestas: dict[date, str],
    empieza_domingo: bool,
) -> Image.Image:
    pagina = Image.new("RGB", (ANCHO, ALTO), "white")
    _pegar_imagen(pagina, imagen, ZONA_IMAGEN)
    draw = ImageDraw.Draw(pagina)

    x0, y0, x1, y1 = ZONA_CUADRICULA
    titulo = f"{MESES[mes - 1]} {anio}"
    draw.text(((x0 + x1) / 2, y0 + 40), titulo, font=_fuente(FUENTE_TITULO, 150), fill=COLOR_TEXTO, anchor="mt")

    nombres = DIAS_DOMINGO if empieza_domingo else DIAS_LUNES
    col = (x1 - x0) / 7
    y_dias = y0 + 290
    fuente_dia = _fuente(FUENTE_TEXTO_NEGRITA, 70)
    for i, nombre in enumerate(nombres):
        color = COLOR_DOMINGO if nombre == "Dom" else COLOR_TEXTO
        draw.text((x0 + col * i + col / 2, y_dias), nombre, font=fuente_dia, fill=color, anchor="mt")

    filas = semanas(anio, mes, empieza_domingo)
    y_grid = y_dias + 130
    alto_fila = (y1 - y_grid) / len(filas)
    fuente_num = _fuente(FUENTE_TEXTO, 90)
    for f, semana in enumerate(filas):
        top = y_grid + f * alto_fila
        draw.line([(x0, top), (x1, top)], fill=COLOR_LINEA, width=4)
        for c, dia in enumerate(semana):
            if not dia:
                continue
            izq = x0 + c * col
            d = date(anio, mes, dia)
            es_domingo = d.weekday() == 6
            color = COLOR_DOMINGO if es_domingo or d in fiestas else COLOR_TEXTO
            draw.text((izq + 30, top + 25), str(dia), font=fuente_num, fill=color)
            if d in fiestas:
                fuente = _texto_ajustado(draw, fiestas[d], int(col - 50), FUENTE_TEXTO, 40)
                draw.text((izq + 30, top + alto_fila - 25), fiestas[d], font=fuente, fill=COLOR_FIESTA, anchor="ld")
    draw.line([(x0, y1), (x1, y1)], fill=COLOR_LINEA, width=4)
    return pagina


def pagina_portada(anio: int, imagen: Path | None) -> Image.Image:
    pagina = Image.new("RGB", (ANCHO, ALTO), "white")
    _pegar_imagen(pagina, imagen, SEGURO)
    if imagen is None:
        draw = ImageDraw.Draw(pagina)
        fuente = _fuente(FUENTE_TITULO, 200)
        draw.text((ANCHO / 2, ALTO / 2), f"Portada {anio}", font=fuente, fill=COLOR_TEXTO, anchor="mm")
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
    parser.add_argument("--fiestas", type=Path, default=Path("scripts/fiestas.json"))
    parser.add_argument("--semana", choices=["domingo", "lunes"], default="domingo")
    parser.add_argument("--vista-previa", action="store_true", help="también guarda una hoja de contacto pequeña")
    args = parser.parse_args()

    args.salida.mkdir(parents=True, exist_ok=True)
    fiestas = cargar_fiestas(args.anio, args.fiestas)
    empieza_domingo = args.semana == "domingo"

    paginas = [("00-portada", pagina_portada(args.anio, buscar_imagen(args.imagenes, "00")))]
    for mes in range(1, 13):
        nombre = f"{mes:02d}-{MESES[mes - 1].lower()}"
        img = buscar_imagen(args.imagenes, f"{mes:02d}")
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
