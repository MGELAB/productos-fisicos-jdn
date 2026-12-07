"""La ilustración se coloca sin que el panel de la cuadrícula tape su arte esencial."""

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


@pytest.fixture(scope="module")
def artes():
    return composicion.cargar_artes(ARTE_JSON)


def colocar(tamano, fin_arte):
    return composicion.colocar(tamano, fin_arte, calendario.CORTE, calendario.LIMITE_ARTE)


def test_configuracion_un_mes_por_ilustracion(artes):
    assert len(artes) == 12
    assert sorted(a.mes for a in artes.values()) == list(range(1, 13))
    for a in artes.values():
        assert a.tamano is not None, a.archivo
        assert 0.5 <= a.fin_arte <= 1, a.archivo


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
    for malo in ({"fin_arte": 0}, {"fin_arte": 1.2}, {"fondo": "ia"}, {"fondo": "color"}, {"lados": "x"}):
        with pytest.raises(ValueError):
            composicion.Arte(**{"archivo": "x.png", "fin_arte": 0.7, **malo})


@pytest.mark.parametrize("archivo", json.loads(ARTE_JSON.read_text(encoding="utf-8"))["ilustraciones"])
def test_el_panel_no_tapa_el_arte_de_ninguna_ilustracion(archivo, artes):
    a = artes[archivo["archivo"]]
    col = colocar(a.tamano_util, a.fin_arte)
    assert col.y_fin_arte <= calendario.LIMITE_ARTE < calendario.PANEL[1]
    # Arriba en el corte, centrada y sin salirse del corte por los lados (no se recorta arte dentro del corte).
    assert col.y == calendario.CORTE[1]
    assert col.ancho <= ANCHO_CORTE
    assert abs((col.x + col.ancho / 2) - calendario.ANCHO / 2) <= 1


def test_a_todo_el_ancho_si_el_fondo_lo_permite():
    col = colocar((3300, 5100), 0.4)
    assert col.ancho == ANCHO_CORTE
    assert col.x == calendario.CORTE[0]


def test_se_reduce_si_el_arte_llega_hasta_abajo():
    col = colocar((3300, 5100), 1.0)
    assert col.ancho < ANCHO_CORTE
    assert col.y + col.alto <= calendario.LIMITE_ARTE


def test_dpi_efectivo():
    col = colocar((2116, 3325), 0.66)
    assert col.dpi == pytest.approx(300 * 2116 / col.ancho, rel=0.01)


def test_mascara_distancia():
    col = composicion.Colocacion(100, 50, 200, 300, 1.0, 0.5)
    m = composicion.mascara_distancia(col, (400, 500), 50)
    assert m.getpixel((150, 100)) == 0  # dentro del arte
    assert m.getpixel((40, 100)) == 255  # lejos, a la izquierda
    assert m.getpixel((150, 420)) == 255  # lejos, abajo
    assert 0 < m.getpixel((75, 100)) < 255  # en la rampa
    assert 0 < m.getpixel((150, 375)) < 255


def arte_de_prueba(tamano=(660, 1020), fin=0.6):
    """Arriba «arte esencial» con ruido (rojo dominante); abajo fondo azul liso."""
    rng = random.Random(1)
    img = Image.new("RGB", tamano, (40, 60, 200))
    corte = round(tamano[1] * fin)
    ruido = Image.new("RGB", (tamano[0], corte))
    ruido.putdata([(200 + rng.randrange(55), rng.randrange(80), rng.randrange(80)) for _ in range(tamano[0] * corte)])
    img.paste(ruido, (0, 0))
    return img


@pytest.mark.parametrize("fondo,lados", [("reflejo", "estirar"), ("reflejo", "reflejo"), ("degradado", "estirar")])
def test_componer_no_altera_el_arte_y_llena_el_lienzo(fondo, lados):
    img = arte_de_prueba()
    config = composicion.Arte(archivo="p.png", fin_arte=0.9, fondo=fondo, lados=lados)
    pagina, col = composicion.componer(img, config, LIENZO, calendario.CORTE, calendario.LIMITE_ARTE)
    assert pagina.size == LIENZO
    assert col.ancho < ANCHO_CORTE  # fin_arte alto: hay que extender los laterales
    esperado = img.resize((col.ancho, col.alto), Image.Resampling.LANCZOS)
    assert ImageChops.difference(pagina.crop(col.caja), esperado).getbbox() is None
    # Las esquinas del sangrado quedan cubiertas con colores del fondo (nada negro ni vacío).
    for punto in (
        (0, 0),
        (calendario.ANCHO - 1, 0),
        (0, calendario.ALTO - 1),
        (calendario.ANCHO - 1, calendario.ALTO - 1),
    ):
        assert sum(pagina.getpixel(punto)) > 60, punto


def test_fondo_color():
    config = composicion.Arte(archivo="p.png", fin_arte=0.9, fondo="color", color=(10, 20, 30))
    pagina, _ = composicion.componer(arte_de_prueba(), config, LIENZO, calendario.CORTE, calendario.LIMITE_ARTE)
    assert pagina.getpixel((0, calendario.ALTO - 1)) == (10, 20, 30)


def test_abrir_arte_comprueba_tamano_y_recorta(tmp_path):
    ruta = tmp_path / "a.png"
    Image.new("RGBA", (120, 200), (255, 0, 0, 255)).save(ruta)
    config = composicion.Arte(archivo="a.png", fin_arte=0.5, tamano=(120, 200), recorte=(10, 5, 10, 5))
    assert composicion.abrir_arte(ruta, config).size == (100, 190)
    with pytest.raises(ValueError):
        composicion.abrir_arte(ruta, composicion.Arte(archivo="a.png", fin_arte=0.5, tamano=(100, 100)))


@pytest.fixture(scope="module")
def fiestas():
    return calendario.cargar_fiestas(RAIZ / "scripts/fiestas-2027.json")


@pytest.mark.parametrize("mes", [1, 5, 12])
def test_pagina_mes_no_dibuja_nada_encima_del_panel(tmp_path, fiestas, mes):
    ruta = tmp_path / "arte.png"
    arte_de_prueba((1650, 2550), fin=0.7).save(ruta)
    config = composicion.Arte(archivo="arte.png", fin_arte=0.7, tamano=(1650, 2550))
    fondo, col = calendario.fondo_mes(ruta, config)
    pagina = calendario.pagina_mes(2027, mes, ruta, fiestas, arte=config, tamano_etiqueta=29)
    arriba = (0, 0, calendario.ANCHO, calendario.PANEL[1])
    assert ImageChops.difference(pagina.crop(arriba), fondo.crop(arriba)).getbbox() is None
    # El final del arte esencial (rojo) sigue a la vista, justo encima del panel.
    r, g, b = pagina.getpixel((calendario.ANCHO // 2, int(col.y_fin_arte) - 3))
    assert r > 150 and b < 120
