"""La ilustración cubre el corte, el sangrado es su reflejo, puede subir sin alterarse y el panel no tapa su arte."""

import json
import random
import sys
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import calendario  # noqa: E402
import composicion  # noqa: E402

ARTE_JSON = RAIZ / "scripts/arte-2027.json"
LIENZO = (calendario.ANCHO, calendario.ALTO)
ANCHO_CORTE = calendario.CORTE[2] - calendario.CORTE[0]
ALTO_CORTE = calendario.CORTE[3] - calendario.CORTE[1]


@pytest.fixture(scope="module")
def artes():
    return composicion.cargar_artes(ARTE_JSON)


def colocar(tamano, fin_arte=1.0, recorte=(0, 0, 0, 0)):
    return composicion.colocar(tamano, calendario.CORTE, fin_arte, recorte)


def test_configuracion_un_mes_por_ilustracion(artes):
    assert len(artes) == 12
    assert sorted(a.mes for a in artes.values()) == list(range(1, 13))
    for a in artes.values():
        assert a.tamano is not None, a.archivo
        assert 0.5 <= a.fin_arte <= 1, a.archivo
        assert 0 <= a.inicio_arte <= 0.15, a.archivo


def test_configuracion_rechaza_errores(tmp_path):
    e = {"archivo": "x.png", "fin_arte": 0.7}
    archivo = tmp_path / "a.json"
    archivo.write_text(json.dumps({"ilustraciones": [e, e]}), encoding="utf-8")
    with pytest.raises(ValueError):
        composicion.cargar_artes(archivo)
    archivo.write_text(
        json.dumps({"ilustraciones": [{**e, "mes": 3}, {"archivo": "y.png", "fin_arte": 0.7, "mes": 3}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        composicion.cargar_artes(archivo)
    for malo in (
        {"fin_arte": 0},
        {"fin_arte": 1.2},
        {"recorte": (-1, 0, 0, 0)},
        {"inicio_arte": 0.7},
        {"inicio_arte": -0.1},
        {"velo": 1.2},
        {"holgura": -1},
        {"respiro": -0.5},
    ):
        with pytest.raises(ValueError):
            composicion.Arte(**{"archivo": "x.png", "fin_arte": 0.7, **malo})


def cubre_el_corte(col, alto_completo=True):
    x0, y0, x1, y1 = calendario.CORTE
    u = col.util
    return u[0] <= x0 and u[1] <= y0 and u[2] >= x1 and (u[3] >= y1 or not alto_completo)


@pytest.mark.parametrize("archivo", json.loads(ARTE_JSON.read_text(encoding="utf-8"))["ilustraciones"])
def test_cada_ilustracion_cubre_el_corte_sin_reducirse(archivo, artes):
    a = artes[archivo["archivo"]]
    col = colocar(a.tamano, a.fin_arte, a.recorte)
    uw, uh = a.tamano_util
    if col.modo == composicion.CUBRIR:
        assert cubre_el_corte(col)
        # Sin recortar arte dentro del corte más allá de lo justo: sobra como mucho lo que pide la proporción.
        sobra_x = (col.util[2] - col.util[0]) - ANCHO_CORTE
        sobra_y = (col.util[3] - col.util[1]) - ALTO_CORTE
        assert min(sobra_x, sobra_y) <= 2
    else:  # casi cuadradas: a todo el ancho del corte y pegadas arriba
        assert uh * ANCHO_CORTE / uw < 0.95 * ALTO_CORTE
        assert cubre_el_corte(col, alto_completo=False)
        assert abs(col.util[1] - calendario.CORTE[1]) <= 1
        assert abs(col.util[2] - col.util[0] - ANCHO_CORTE) <= 2


@pytest.fixture(scope="module")
def fiestas():
    return calendario.cargar_fiestas(RAIZ / "scripts/fiestas-2027.json")


@pytest.mark.parametrize("archivo", json.loads(ARTE_JSON.read_text(encoding="utf-8"))["ilustraciones"])
def test_el_panel_no_tapa_el_arte_esencial_o_queda_explicado(archivo, artes, fiestas):
    a = artes[archivo["archivo"]]
    col = calendario.colocacion_de(a)
    e = calendario.elegir_disposicion(2027, a.mes, fiestas, col)
    if e.deficit > 0:
        assert a.bajo_panel, f"{a.archivo}: el panel tapa arte esencial y no se explica en «bajo_panel»"
    elif a.velo is not None:  # el panel empieza justo sobre el velo (solapa su borde suavizado)
        assert col.y_fin_arte <= col.y_velo and col.y_velo - e.geometria.panel[1] <= calendario.SOLAPE_VELO + 1
    else:
        assert col.y_fin_arte - e.disposicion.desplazamiento <= e.geometria.panel[1]
    d = e.disposicion.desplazamiento
    assert d <= composicion.desplazamiento_maximo(col, calendario.CORTE, calendario.RESPIRO_ARRIBA)
    # Al subir, sobre el arte esencial queda al menos el respiro (≈ 1.2 % del alto del corte), salvo
    # que la ilustración acepte perder un poco de su borde (febrero: el extremo del halo).
    respiro = calendario.RESPIRO_ARRIBA if a.respiro is None else a.respiro
    if d:
        assert col.y_inicio_arte - d >= calendario.CORTE[1] + respiro * ALTO_CORTE - 1
    if col.modo == composicion.ARRIBA:  # entre el arte y el panel no queda hueco visible
        assert col.y + col.alto >= e.geometria.panel[1] - 1


def test_solo_los_meses_sin_salida_tapan_algo(artes, fiestas):
    tapan = {
        a.mes
        for a in artes.values()
        if calendario.elegir_disposicion(2027, a.mes, fiestas, calendario.colocacion_de(a)).deficit
    }
    # Julio y noviembre llegan casi hasta abajo; en septiembre, con el margen inferior de 0.5″,
    # el panel tapa la punta del rayo más bajo (≈ 70 px con su contorno). Ninguno puede subir.
    assert tapan == {7, 9, 11}
    sep = next(a for a in artes.values() if a.mes == 9)
    assert calendario.elegir_disposicion(2027, 9, fiestas, calendario.colocacion_de(sep)).deficit <= 70
    for a in artes.values():
        if a.mes in tapan:
            assert composicion.desplazamiento_maximo(calendario.colocacion_de(a), calendario.CORTE, 0.012) == 0


def test_medidas_de_las_ilustraciones_reales():
    assert colocar((3300, 5100)).escala == pytest.approx(3305 / 3300, abs=5e-4)
    col = colocar((3300, 5100))  # noviembre (2.ª versión, antes 2116 × 3325 a ≈ 192 DPI)
    assert col.modo == composicion.CUBRIR and 299 <= col.dpi <= 300
    assert colocar((2116, 3325)).dpi < 200  # el original anterior no llegaba
    abril = colocar((3307, 5100))
    assert abril.modo == composicion.CUBRIR and abril.ancho - ANCHO_CORTE <= 6
    assert colocar((3300, 3570)).modo == composicion.ARRIBA  # octubre
    assert colocar((2904, 3142)).modo == composicion.ARRIBA  # diciembre
    julio = colocar((3371, 5171), recorte=(35, 35, 36, 36))
    assert julio.escala == pytest.approx(3305 / 3300, abs=1e-3)
    assert julio.x < calendario.CORTE[0] - 30  # su sangrado propio cae fuera del corte


def test_las_ilustraciones_a_pagina_completa_van_a_300_dpi(artes):
    # Desde que noviembre llegó en 3300 × 5100, ninguna se amplía para cubrir el corte.
    for a in artes.values():
        col = calendario.colocacion_de(a)
        if col.modo == composicion.CUBRIR:
            assert col.dpi >= 299, a.archivo
    nov = next(a for a in artes.values() if a.mes == 11)
    assert nov.tamano == (3300, 5100)


def arte_de_prueba(tamano=(660, 1020), semilla=1):
    """Ruido de colores: cualquier escalado, desplazamiento o filtro se nota."""
    rng = random.Random(semilla)
    img = Image.new("RGB", tamano)
    img.putdata([(rng.randrange(256), rng.randrange(256), rng.randrange(256)) for _ in range(tamano[0] * tamano[1])])
    return img


def test_componer_el_corte_es_el_original_reescalado_y_el_sangrado_es_reflejo():
    img = arte_de_prueba((330, 510))  # proporción 11 × 17
    pagina, col = composicion.componer(img, composicion.Arte(archivo="p.png", fin_arte=0.7), LIENZO, calendario.CORTE)
    assert pagina.size == LIENZO and col.modo == composicion.CUBRIR
    esperado = img.resize((col.ancho, col.alto), Image.Resampling.LANCZOS)
    x0, y0, x1, y1 = calendario.CORTE
    dentro = pagina.crop(calendario.CORTE)
    assert (
        ImageChops.difference(dentro, esperado.crop((x0 - col.x, y0 - col.y, x1 - col.x, y1 - col.y))).getbbox() is None
    )
    # Sangrado: espejo exacto de los bordes del arte (sin desenfoque).
    for d in (1, 50, 200):
        izq = col.x - d
        assert pagina.getpixel((izq, 2000)) == esperado.getpixel((d - 1, 2000 - col.y))
        der = col.x + col.ancho - 1 + d
        assert pagina.getpixel((der, 2000)) == esperado.getpixel((col.ancho - d, 2000 - col.y))
    for d in (1, 40):
        assert pagina.getpixel((1000, col.y - d)) == esperado.getpixel((1000 - col.x, d - 1))
        abajo = col.y + col.alto - 1 + d
        assert pagina.getpixel((1000, abajo)) == esperado.getpixel((1000 - col.x, col.alto - d))
    # Esquinas: espejo en las dos direcciones.
    assert pagina.getpixel((col.x - 3, col.y - 2)) == esperado.getpixel((2, 1))


def test_componer_aprovecha_el_sangrado_propio():
    img = arte_de_prueba((340, 520), semilla=2)
    config = composicion.Arte(archivo="j.png", fin_arte=0.7, recorte=(5, 5, 5, 5))
    pagina, col = composicion.componer(img, config, LIENZO, calendario.CORTE)
    assert col.util[0] <= calendario.CORTE[0] and col.util[2] >= calendario.CORTE[2]
    esperado = img.resize((col.ancho, col.alto), Image.Resampling.LANCZOS)
    assert ImageChops.difference(pagina.crop(col.caja), esperado).getbbox() is None


def test_componer_casi_cuadrada_va_arriba_y_continua_el_borde():
    img = arte_de_prueba((330, 357), semilla=3)
    pagina, col = composicion.componer(img, composicion.Arte(archivo="o.png", fin_arte=0.9), LIENZO, calendario.CORTE)
    assert col.modo == composicion.ARRIBA
    esperado = img.resize((col.ancho, col.alto), Image.Resampling.LANCZOS)
    assert ImageChops.difference(pagina.crop(col.caja), esperado).getbbox() is None
    # Debajo del arte, cada columna repite un solo color (el del borde inferior suavizado).
    abajo = pagina.crop((col.x, col.y + col.alto, col.x + col.ancho, calendario.ALTO))
    assert ImageChops.difference(abajo, abajo.crop((0, 0, abajo.width, 1)).resize(abajo.size)).getbbox() is None


def test_abrir_arte_comprueba_tamano_y_conserva_el_sangrado(tmp_path):
    ruta = tmp_path / "a.png"
    Image.new("RGBA", (120, 200), (255, 0, 0, 255)).save(ruta)
    config = composicion.Arte(archivo="a.png", fin_arte=0.5, tamano=(120, 200), recorte=(10, 5, 10, 5))
    assert composicion.abrir_arte(ruta, config).size == (120, 200)
    assert config.tamano_util == (100, 190)
    with pytest.raises(ValueError):
        composicion.abrir_arte(ruta, composicion.Arte(archivo="a.png", fin_arte=0.5, tamano=(100, 100)))


def test_desplazar_sube_la_ilustracion_sin_alterar_pixeles():
    img = arte_de_prueba((330, 510), semilla=4)
    config = composicion.Arte(archivo="p.png", fin_arte=0.8, inicio_arte=0.1)
    normal, col = composicion.componer(img, config, LIENZO, calendario.CORTE)
    subida, col_s = composicion.componer(img, config, LIENZO, calendario.CORTE, desplazamiento=97)
    assert (
        col_s.escala == col.escala and col_s.y == col.y - 97 and col_s.y_fin_arte == pytest.approx(col.y_fin_arte - 97)
    )
    # El arte es el mismo, 97 px más arriba.
    x0, y0, x1, y1 = calendario.CORTE
    assert (
        ImageChops.difference(subida.crop((x0, y0, x1, y1 - 200)), normal.crop((x0, y0 + 97, x1, y1 - 103))).getbbox()
        is None
    )
    # Abajo, lo que queda sin arte es el espejo de su borde inferior.
    fondo = col_s.y + col_s.alto
    for d in (1, 30, 90):
        assert subida.getpixel((1000, fondo - 1 + d)) == subida.getpixel((1000, fondo - d))
    maximo = composicion.desplazamiento_maximo(col, calendario.CORTE, 0.012)
    assert maximo == int(col.y_inicio_arte - (calendario.CORTE[1] + 0.012 * ALTO_CORTE))
    casi_cuadrada = colocar((3300, 3570))
    assert composicion.desplazamiento_maximo(casi_cuadrada, calendario.CORTE, 0.012) == 0


@pytest.mark.parametrize("mes", [1, 2, 5, 12])
def test_pagina_mes_solo_dibuja_dentro_del_panel(tmp_path, fiestas, mes):
    ruta = tmp_path / "arte.png"
    arte_de_prueba((330, 510)).save(ruta)
    config = composicion.Arte(
        archivo="arte.png", fin_arte=0.83 if mes == 2 else 0.7, inicio_arte=0.05, tamano=(330, 510)
    )
    fondo, e = calendario.fondo_y_disposicion(2027, mes, ruta, fiestas, arte=config)
    pagina = calendario.pagina_mes(2027, mes, ruta, fiestas, arte=config, tamano_etiqueta=30)
    g = e.geometria
    diferencia = ImageChops.difference(pagina, fondo).getbbox()
    assert diferencia is not None
    x0, y0, x1, y1 = diferencia
    assert x0 >= g.panel[0] and y0 >= g.panel[1] and x1 <= g.panel[2] + 1 and y1 <= g.panel[3] + 1
    if mes == 2:  # febrero: 4 filas con «21/28» y la ilustración subida
        assert g.filas == 4 and e.disposicion.desplazamiento > 0


def test_con_velo_el_panel_lo_tapa_de_lado_a_lado(tmp_path, fiestas):
    """Mayo: el panel empieza justo sobre el velo del artista, a todo el ancho y sin esquinas redondeadas."""
    img = Image.new("RGB", (3300, 5100), (20, 50, 90))  # a tamaño real: el escalado no emborrona el borde
    ImageDraw.Draw(img).rectangle((0, 3570, 3300, 5100), fill=(150, 160, 180))  # «velo» desde 0.7
    ruta = tmp_path / "velo.png"
    img.save(ruta)
    config = composicion.Arte(archivo="velo.png", fin_arte=0.7, velo=0.7, tamano=(3300, 5100))
    pagina = calendario.pagina_mes(2027, 5, ruta, fiestas, arte=config, tamano_etiqueta=30)
    _, e = calendario.fondo_y_disposicion(2027, 5, ruta, fiestas, arte=config)
    g = e.geometria
    assert g.a_lo_ancho and g.filas == 6 and not e.disposicion.partir
    top = g.panel[1]
    # Ni una fila de velo a la vista: justo encima del panel, el fondo; desde el panel, crema de lado a lado.
    for x in (0, 5, 240, 300, 1886, 3480, 3530, calendario.ANCHO - 1):
        assert pagina.getpixel((x, top)) == calendario.CREMA, x
        assert pagina.getpixel((x, top - 1)) == (20, 50, 90), x
        # Por debajo, como en los demás meses, se ve la ilustración (aquí, el velo del artista).
        assert pagina.getpixel((x, g.panel[3])) == calendario.CREMA, x
        assert pagina.getpixel((x, g.panel[3] + 1)) == (150, 160, 180), x


def test_bajo_el_panel_se_ve_la_ilustracion(tmp_path, fiestas):
    """Cliente: «que abajo no esté blanco: que aparezca el diseño mismo del ilustrador»."""
    ruta = tmp_path / "arte.png"
    img = arte_de_prueba((330, 510))
    img.save(ruta)
    config = composicion.Arte(archivo="arte.png", fin_arte=0.7, tamano=(330, 510))
    pagina = calendario.pagina_mes(2027, 4, ruta, fiestas, arte=config, tamano_etiqueta=30)
    fondo, _ = composicion.componer(img, config, LIENZO, calendario.CORTE)
    y = calendario.Y_FIN_PANEL + 1
    # De lado a lado y hasta el borde de la página, la ilustración tal cual (sin subir, sin fundido).
    franja = (0, y, calendario.ANCHO, calendario.ALTO)
    assert ImageChops.difference(pagina.crop(franja), fondo.crop(franja)).getbbox() is None
    # Esquinas inferiores redondeadas: en la esquina del rectángulo del panel asoma la ilustración.
    x0, _, x1, y1 = calendario.PANEL_X[0], 0, calendario.PANEL_X[1], calendario.Y_FIN_PANEL
    assert pagina.getpixel((x0, y1)) == fondo.getpixel((x0, y1))
    assert pagina.getpixel((x1, y1)) == fondo.getpixel((x1, y1))
    assert pagina.getpixel((1886, y1)) == calendario.CREMA


def test_bajo_el_panel_de_una_ilustracion_subida_asoma_su_borde_real():
    img = arte_de_prueba((330, 510), semilla=6)
    config = composicion.Arte(archivo="p.png", fin_arte=0.8, inicio_arte=0.1)
    assert composicion.franja_bajo_panel(img, config, LIENZO, calendario.CORTE) is None  # sin subir: la misma página
    sin_subir, _ = composicion.componer(img, config, LIENZO, calendario.CORTE)
    baja = composicion.franja_bajo_panel(img, config, LIENZO, calendario.CORTE, desplazamiento=97)
    # Es la ilustración sin subir (su borde inferior real, no el espejo del tramo subido).
    assert ImageChops.difference(baja, sin_subir).getbbox() is None


def test_bajo_el_panel_de_una_casi_cuadrada_sigue_su_franja_inferior():
    img = arte_de_prueba((330, 357), semilla=3)
    config = composicion.Arte(archivo="o.png", fin_arte=0.9)
    _, col = composicion.componer(img, config, LIENZO, calendario.CORTE)
    baja = composicion.franja_bajo_panel(img, config, LIENZO, calendario.CORTE)
    esperado = img.resize((col.ancho, col.alto), Image.Resampling.LANCZOS)
    # Su última fila cae en la última fila del corte; encima, la franja inferior sin reflejar.
    fin = calendario.CORTE[3] - 1
    for d in (0, 1, 60, 119):
        assert baja.getpixel((1000, fin - d)) == esperado.getpixel((1000 - col.x, col.alto - 1 - d)), d
    assert baja.getpixel((1000, fin + 5)) == esperado.getpixel((1000 - col.x, col.alto - 5))  # sangrado: espejo


def test_mascara_bajo_panel_funde_solo_junto_al_panel():
    m = calendario.mascara_bajo_panel()
    y = calendario.Y_FIN_PANEL
    assert m.getpixel((0, y - calendario.TRANSICION_BAJO_PANEL)) == 0
    assert 0 < m.getpixel((0, y - 30)) < 255
    assert m.getpixel((1886, y + 1)) == m.getpixel((0, calendario.ALTO - 1)) == 255


def papel_con_trazo(tamano=(400, 300), semilla=5):
    """Fondo claro con textura suave y un trazo oscuro de 6 px en la caja (40, 40)–(160, 100)."""
    rng = random.Random(semilla)
    img = Image.new("RGB", tamano)
    img.putdata([(225 + rng.randrange(-6, 7), 190 + rng.randrange(-6, 7), 200) for _ in range(tamano[0] * tamano[1])])
    ImageDraw.Draw(img).line((50, 90, 90, 50, 150, 90), fill=(120, 90, 80), width=6)
    return img


def test_aplicar_firma_copia_solo_el_trazo_al_destino():
    img = papel_con_trazo()
    firma = composicion.Firma(origen=(40, 40, 160, 100), destino=(220, 180), escala=0.8)
    salida = composicion.aplicar_firma(img, firma)
    assert salida.size == img.size and img.getpixel((70, 70)) == papel_con_trazo().getpixel((70, 70))
    destino = (220, 180, 220 + 96, 180 + 48)  # caja de origen (120 × 60) al 80 %
    cambio = ImageChops.difference(salida, img).getbbox()
    assert cambio is not None
    # Nada cambia fuera de la caja de destino (ni el trazo original ni el resto del fondo).
    assert cambio[0] >= destino[0] and cambio[1] >= destino[1]
    assert cambio[2] <= destino[2] and cambio[3] <= destino[3]
    # El trazo aparece en el destino, casi tan oscuro como el original (el escalado lo suaviza):
    # el punto medio del tramo (50, 90)–(90, 50) del origen cae en (220 + 24, 180 + 24).
    oscuro_original = img.convert("L").crop((40, 40, 160, 100)).getextrema()[0]
    oscuro_copia = salida.convert("L").crop(destino).getextrema()[0]
    assert oscuro_copia <= oscuro_original + 15
    assert salida.convert("L").getpixel((244, 204)) < img.convert("L").getpixel((244, 204)) - 50
    # Sin halo ni rectángulo: el fondo del destino lejos del trazo queda intacto.
    for punto in ((224, 184), (312, 184), (264, 224)):
        assert salida.getpixel(punto) == img.getpixel(punto), punto


def test_firma_con_color_propio():
    """Septiembre: la firma copiada va en crema para leerse sobre el cielo (más oscuro que el papel)."""
    img = papel_con_trazo()
    crema = (250, 245, 232)
    firma = composicion.Firma(origen=(40, 40, 160, 100), destino=(220, 180), escala=1.0, color=crema)
    capa = composicion.capa_firma(img, firma.origen, firma.color)
    assert capa.getchannel("A").getextrema()[1] == 255  # opaca en el trazo
    salida = composicion.aplicar_firma(img, firma)
    # El punto medio del tramo (50, 90)–(90, 50) del origen, ya en el destino: crema, no marrón.
    assert salida.getpixel((220 + 30, 180 + 30)) == crema
    assert img.getpixel((70, 70)) == salida.getpixel((70, 70))  # el original no cambia


def papel_con_textura(tamano=(400, 300), semilla=7):
    """Fondo con manchas (bloques de 6 px de dos tonos de rosa) más grano por píxel, y el trazo
    oscuro de `papel_con_trazo` en la caja (40, 40)–(160, 100)."""
    rng = random.Random(semilla)
    img = Image.new("RGB", tamano)
    manchas = [rng.random() < 0.4 for _ in range((tamano[0] // 6 + 1) * (tamano[1] // 6 + 1))]
    fila = tamano[0] // 6 + 1
    img.putdata(
        [
            ((214, 170, 185) if manchas[(y // 6) * fila + x // 6] else (232, 210, 205))[:2]
            + (200 + rng.randrange(-5, 6),)
            for y in range(tamano[1])
            for x in range(tamano[0])
        ]
    )
    ImageDraw.Draw(img).line((50, 90, 90, 50, 150, 90), fill=(120, 90, 80), width=6)
    return img


def test_borrar_firma_quita_el_trazo_y_no_toca_nada_mas():
    img = papel_con_textura()
    origen = (40, 40, 160, 100)
    mascara = composicion.mascara_firma(img, origen)
    salida = composicion.borrar_firma(img, origen)
    assert salida.size == img.size
    # Fuera de la máscara (trazo ensanchado 3 px) no cambia ni un píxel.
    en_pagina = Image.new("L", img.size, 0)
    en_pagina.paste(mascara, origen[:2])
    cambio = ImageChops.difference(salida, img).convert("L").point(lambda v: 255 if v else 0)
    assert cambio.getbbox() is not None
    assert ImageChops.subtract(cambio, en_pagina).getbbox() is None
    # La máscara cubre el trazo con su borde, sin pasar de 3 px más allá.
    trazo = Image.new("L", img.size, 0)
    ImageDraw.Draw(trazo).line((50, 90, 90, 50, 150, 90), fill=255, width=6)
    assert ImageChops.subtract(trazo, en_pagina).getbbox() is None
    assert ImageChops.subtract(en_pagina, trazo.filter(ImageFilter.MaxFilter(11))).getbbox() is None
    # El trazo desaparece: bajo él, la luz y los tonos son los del fondo de alrededor.
    luz_fondo = ImageStat.Stat(img.convert("L"), ImageChops.invert(en_pagina)).mean[0]
    luz_borrado = ImageStat.Stat(salida.convert("L"), trazo)
    assert abs(luz_borrado.mean[0] - luz_fondo) < 6
    assert luz_borrado.extrema[0][0] > 160  # el trazo tenía luz ≈ 98; el fondo, ≥ 180
    # …y conserva la textura (no es un parche liso): la variación se parece a la del fondo.
    assert luz_borrado.stddev[0] > 0.5 * ImageStat.Stat(img.convert("L"), ImageChops.invert(en_pagina)).stddev[0]
    # Sin `borrar_origen`, `aplicar_firma` deja el original; con él, también lo borra.
    firma = composicion.Firma(origen=origen, destino=(220, 180))
    assert composicion.aplicar_firma(img, firma).getpixel((70, 70)) == img.getpixel((70, 70))
    borrada = composicion.aplicar_firma(img, replace(firma, borrar_origen=True))
    assert borrada.crop(origen).tobytes() == salida.crop(origen).tobytes()


def test_componer_borra_la_firma_original():
    img = papel_con_textura((330, 510))
    firma = composicion.Firma(origen=(40, 40, 160, 100), destino=(150, 350), borrar_origen=True)
    config = composicion.Arte(archivo="f.png", fin_arte=0.7, firma=firma)
    pagina, col = composicion.componer(img, config, LIENZO, calendario.CORTE)
    esperado, _ = composicion.componer(
        composicion.borrar_firma(img, firma.origen), replace(config, firma=None), LIENZO, calendario.CORTE
    )
    # En la zona de origen, la página es la del original ya borrado (sin rastro del trazo).
    caja = tuple(
        round(v)
        for v in (col.x + 40 * col.escala, col.y + 40 * col.escala, col.x + 160 * col.escala, col.y + 100 * col.escala)
    )
    assert pagina.crop(caja).tobytes() == esperado.crop(caja).tobytes()


def test_firma_rechaza_errores():
    for malo in (
        {"origen": (10, 10, 5, 20)},
        {"origen": (-1, 0, 5, 5)},
        {"escala": 0.2},
        {"color": (300, 0, 0)},
        {"color": (1, 2)},
    ):
        with pytest.raises(ValueError):
            composicion.Firma(**{"origen": (0, 0, 10, 10), "destino": (0, 0), **malo})
    img = papel_con_trazo()
    with pytest.raises(ValueError):  # el destino se sale de la ilustración
        composicion.aplicar_firma(img, composicion.Firma(origen=(40, 40, 160, 100), destino=(350, 280)))
    with pytest.raises(ValueError):  # caja sin trazo
        liso = Image.new("RGB", (100, 100), (230, 200, 200))
        composicion.aplicar_firma(liso, composicion.Firma((0, 0, 50, 50), (50, 50)))


def test_componer_aplica_la_firma():
    img = papel_con_trazo((330, 510))
    # Destino pegado al borde derecho del original: la firma no debe reflejarse en el sangrado.
    firma = composicion.Firma(origen=(40, 40, 160, 100), destino=(205, 350), escala=1.0)
    sin, col = composicion.componer(img, composicion.Arte(archivo="f.png", fin_arte=0.7), LIENZO, calendario.CORTE)
    con, _ = composicion.componer(
        img, composicion.Arte(archivo="f.png", fin_arte=0.7, firma=firma), LIENZO, calendario.CORTE
    )
    cambio = ImageChops.difference(con, sin).getbbox()
    assert cambio is not None
    # Solo cambia la zona de destino (en la página, con el margen del escalado ×10 de la prueba).
    margen = 3 * col.escala + 2
    assert cambio[0] >= col.x + 205 * col.escala - margen and cambio[1] >= col.y + 350 * col.escala - margen
    assert cambio[3] <= col.y + 410 * col.escala + margen
    assert cambio[2] <= col.x + col.ancho  # el sangrado de la derecha no cambia


def test_la_firma_de_septiembre_queda_a_la_vista(artes, fiestas):
    con_firma = [a for a in artes.values() if a.firma]
    assert [a.mes for a in con_firma] == [9]
    a = con_firma[0]
    f = a.firma
    col = calendario.colocacion_de(a)
    e = calendario.elegir_disposicion(2027, a.mes, fiestas, col)
    ancho, alto = f.origen[2] - f.origen[0], f.origen[3] - f.origen[1]
    x0, y0 = f.destino
    x1, y1 = x0 + ancho * f.escala, y0 + alto * f.escala
    assert x1 <= a.tamano[0] and y1 <= a.tamano[1]
    # En la página: dentro de la zona segura y por encima del panel, con ≥ 30 px de aire bajo el
    # trazo (en la caja de origen, el trazo termina 13 px antes de su borde inferior).
    pagina_x1 = col.x + x1 * col.escala
    pagina_y_trazo = col.y - e.disposicion.desplazamiento + (y1 - 13 * f.escala) * col.escala
    assert col.x + x0 * col.escala >= calendario.SEGURO[0]
    assert pagina_x1 <= calendario.SEGURO[2]
    assert pagina_y_trazo <= e.geometria.panel[1] - 30
    assert 0.75 <= f.escala <= 1
    assert f.borrar_origen  # la original asomaría partida bajo el panel: se borra de su sitio
    # Clara para leerse sobre el cielo azul verdoso (cliente: «ponla más clara para que se lea»).
    assert f.color is not None and min(f.color) >= 225
