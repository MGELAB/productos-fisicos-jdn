"""La ilustración cubre el corte, el sangrado es su reflejo, puede subir sin alterarse y el panel no tapa su arte."""

import json
import random
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageChops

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
    else:
        assert col.y_fin_arte - e.disposicion.desplazamiento <= e.geometria.panel[1]
    d = e.disposicion.desplazamiento
    assert d <= composicion.desplazamiento_maximo(col, calendario.CORTE, calendario.RESPIRO_ARRIBA)
    # Al subir, sobre el arte esencial queda al menos el respiro (≈ 1.2 % del alto del corte).
    if d:
        assert col.y_inicio_arte - d >= calendario.CORTE[1] + 0.012 * ALTO_CORTE - 1
    if col.modo == composicion.ARRIBA:  # entre el arte y el panel no queda hueco visible
        assert col.y + col.alto >= e.geometria.panel[1] - 1


def test_solo_los_meses_sin_salida_tapan_algo(artes, fiestas):
    tapan = {
        a.mes
        for a in artes.values()
        if calendario.elegir_disposicion(2027, a.mes, fiestas, calendario.colocacion_de(a)).deficit
    }
    assert tapan == {7, 11}


def test_medidas_de_las_ilustraciones_reales():
    assert colocar((3300, 5100)).escala == pytest.approx(3305 / 3300, abs=5e-4)
    col = colocar((2116, 3325))  # noviembre
    assert col.modo == composicion.CUBRIR and 185 <= col.dpi <= 195
    abril = colocar((3307, 5100))
    assert abril.modo == composicion.CUBRIR and abril.ancho - ANCHO_CORTE <= 6
    assert colocar((3300, 3570)).modo == composicion.ARRIBA  # octubre
    assert colocar((2904, 3142)).modo == composicion.ARRIBA  # diciembre
    julio = colocar((3371, 5171), recorte=(35, 35, 36, 36))
    assert julio.escala == pytest.approx(3305 / 3300, abs=1e-3)
    assert julio.x < calendario.CORTE[0] - 30  # su sangrado propio cae fuera del corte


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
