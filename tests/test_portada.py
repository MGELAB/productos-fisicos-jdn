"""La portada de arte final solo se recorta: ni se escala ni se dibuja nada encima."""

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
# Caja vertical del contenido (logo JDN arriba, última línea de créditos abajo) medida sobre el
# arte real del cliente, que no está en el repo.
CONTENIDO_Y = (863, 5449)


def arte_sintetico(ruta: Path, tamano=(calendario.ANCHO, 5829), modo="RGB") -> Image.Image:
    """Cada fila de 8 px con un color distinto: cualquier desplazamiento o escalado se nota."""
    rnd = random.Random(7)
    franjas = Image.new("RGB", (4, tamano[1] // 8 + 1))
    franjas.putdata(
        [(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)) for _ in range(franjas.width * franjas.height)]
    )
    img = franjas.resize((tamano[0], franjas.height * 8), Image.Resampling.NEAREST).crop((0, 0, *tamano))
    img.convert(modo).save(ruta)
    return img


def test_configuracion_de_la_portada_en_el_repo():
    p = composicion.cargar_portada(ARTE_JSON)
    assert p is not None and p.archivo == "portada.png"
    ancho, alto = p.tamano
    assert ancho == calendario.ANCHO
    assert p.recorte_superior + calendario.ALTO <= alto
    # Con el recorte elegido, el contenido cae dentro de la zona segura y centrado (±1 px).
    arriba = CONTENIDO_Y[0] - p.recorte_superior - calendario.SEGURO[1]
    abajo = calendario.SEGURO[3] - (CONTENIDO_Y[1] - p.recorte_superior)
    assert arriba > 0 and abajo > 0
    assert abs(arriba - abajo) <= 1


def test_recortar_sin_escalar_ni_tocar_pixeles(tmp_path):
    ruta = tmp_path / "portada.png"
    original = arte_sintetico(ruta)
    config = composicion.Portada("portada.png", recorte_superior=471, tamano=original.size)
    pagina = composicion.recortar_portada(ruta, config, LIENZO)
    assert pagina.size == LIENZO
    esperado = original.crop((0, 471, calendario.ANCHO, 471 + calendario.ALTO))
    assert ImageChops.difference(pagina, esperado).getbbox() is None


def test_pagina_portada_con_arte_final_no_dibuja_nada(tmp_path):
    ruta = tmp_path / "portada.png"
    arte_sintetico(ruta, modo="RGBA")
    config = composicion.Portada("portada.png", recorte_superior=100)
    pagina = calendario.pagina_portada(2027, ruta, config)
    assert ImageChops.difference(pagina, composicion.recortar_portada(ruta, config, LIENZO)).getbbox() is None


def test_pagina_portada_de_respaldo(tmp_path):
    ruta = tmp_path / "00-portada.png"
    Image.new("RGB", (330, 510), (255, 0, 0)).save(ruta)
    pagina = calendario.pagina_portada(2027, ruta)
    assert pagina.size == LIENZO
    assert pagina.getpixel((0, 0)) == (255, 255, 255)  # margen blanco fuera de la zona segura
    assert pagina.getpixel((calendario.ANCHO // 2, calendario.ALTO // 2)) == (255, 0, 0)
    # Sin imagen, aunque haya configuración de arte final, sale el rótulo provisional.
    assert calendario.pagina_portada(2027, None, composicion.Portada("portada.png", 0)).size == LIENZO


def test_recortar_rechaza_tamanos_que_obligarian_a_escalar(tmp_path):
    ruta = tmp_path / "portada.png"
    arte_sintetico(ruta, tamano=(calendario.ANCHO, calendario.ALTO + 50))
    with pytest.raises(ValueError):  # no llega al alto de la página con ese recorte
        composicion.recortar_portada(ruta, composicion.Portada("portada.png", 51), LIENZO)
    with pytest.raises(ValueError):  # el tamaño no es el de la configuración
        composicion.recortar_portada(ruta, composicion.Portada("portada.png", 0, tamano=(1, 1)), LIENZO)
    estrecha = tmp_path / "estrecha.png"
    arte_sintetico(estrecha, tamano=(calendario.ANCHO - 2, 5829))
    with pytest.raises(ValueError):  # otro ancho: habría que escalar
        composicion.recortar_portada(estrecha, composicion.Portada("estrecha.png", 0), LIENZO)
    with pytest.raises(ValueError):
        composicion.Portada("portada.png", -1)


def test_cargar_portada_e_imagen_portada(tmp_path):
    sin = tmp_path / "sin.json"
    sin.write_text(json.dumps({"ilustraciones": []}), encoding="utf-8")
    assert composicion.cargar_portada(sin) is None

    con = tmp_path / "con.json"
    con.write_text(json.dumps({"portada": {"archivo": "final.png", "recorte_superior": 40}}), encoding="utf-8")
    config = composicion.cargar_portada(con)
    assert config == composicion.Portada("final.png", 40)

    carpeta = tmp_path / "arte"
    carpeta.mkdir()
    assert calendario.imagen_portada(carpeta, config) == (None, None)
    Image.new("RGB", (10, 10)).save(carpeta / "00-portada.png")
    assert calendario.imagen_portada(carpeta, config) == (carpeta / "00-portada.png", None)
    Image.new("RGB", (10, 10)).save(carpeta / "final.png")
    assert calendario.imagen_portada(carpeta, config) == (carpeta / "final.png", config)
