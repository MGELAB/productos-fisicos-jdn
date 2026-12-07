import json
import sys
from datetime import date
from pathlib import Path

import pytest
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import calendario  # noqa: E402

URL = "https://open.spotify.com/episode/3of0OJhv11rO2BHEQqyC91"


@pytest.fixture(scope="module")
def fiestas():
    return calendario.cargar_fiestas(RAIZ / "scripts/fiestas-2027.json")


def test_pascua_fechas_conocidas():
    assert calendario.pascua(2024) == date(2024, 3, 31)
    assert calendario.pascua(2025) == date(2025, 4, 20)
    assert calendario.pascua(2026) == date(2026, 4, 5)
    assert calendario.pascua(2027) == date(2027, 3, 28)


def test_fiestas_moviles_2027():
    f = calendario.fiestas_moviles(2027)
    assert f[date(2027, 2, 10)] == "Miércoles de Ceniza"
    assert f[date(2027, 3, 21)] == "Domingo de Ramos"
    assert f[date(2027, 3, 26)] == "Viernes Santo"
    assert f[date(2027, 5, 16)] == "Pentecostés"


def test_semanas_empiezan_en_domingo():
    # 1 de enero de 2027 es viernes.
    domingo = calendario.semanas(2027, 1, empieza_domingo=True)
    assert domingo[0] == [0, 0, 0, 0, 0, 1, 2]
    lunes = calendario.semanas(2027, 1, empieza_domingo=False)
    assert lunes[0] == [0, 0, 0, 0, 1, 2, 3]
    assert max(max(s) for s in domingo) == 31
    assert len(domingo) == 6
    assert len(calendario.semanas(2027, 12)) == 5


def test_cargar_fiestas(fiestas):
    guadalupe = fiestas[date(2027, 12, 12)]
    assert guadalupe.etiqueta == "Ntra. Sra. de Guadalupe"
    assert guadalupe.qr and guadalupe.url == URL
    assert not fiestas[date(2027, 12, 28)].qr
    assert sum(f.qr for f in fiestas.values()) == 51


def test_cargar_fiestas_rechaza_fechas_repetidas(tmp_path):
    e = {"fecha": "2027-12-12", "etiqueta": "x", "rango": "F", "qr": False}
    archivo = tmp_path / "f.json"
    archivo.write_text(json.dumps({"fiestas": [e, e]}), encoding="utf-8")
    with pytest.raises(ValueError):
        calendario.cargar_fiestas(archivo)


def test_qr_tamano_y_colores():
    img = calendario.imagen_qr(URL)
    # Versión 4 (33 módulos) + 3 módulos de silencio por lado, a 6 px por módulo.
    assert img.size == ((33 + 2 * calendario.ZONA_SILENCIO) * calendario.PX_MODULO,) * 2
    assert img.width - 2 * calendario.ZONA_SILENCIO * calendario.PX_MODULO >= 180  # ≥ 0.6″ a 300 DPI
    assert {color for _, color in img.getcolors()} == {(0, 0, 0), (255, 255, 255)}
    borde = img.crop((0, 0, img.width, calendario.ZONA_SILENCIO * calendario.PX_MODULO))
    assert [color for _, color in borde.getcolors()] == [(255, 255, 255)]


def test_qr_se_decodifica():
    # opencv solo se usa para verificar; si no está instalado, se salta.
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    texto, _, _ = cv2.QRCodeDetector().detectAndDecode(np.array(calendario.imagen_qr(URL).convert("L")))
    assert texto == URL


def test_tamano_etiqueta_legible(fiestas):
    assert calendario.tamano_etiqueta_anio(2027, fiestas) >= calendario.TAM_ETIQUETA_MIN >= 29


@pytest.mark.parametrize("mes", range(1, 13))
def test_celdas_sin_encimar_y_dentro_de_la_zona(mes, fiestas):
    tamano = calendario.tamano_etiqueta_anio(2027, fiestas)
    x0, y0, x1, y1 = calendario.ZONA_CUADRICULA
    zona = calendario.Caja(x0, y0, x1, y1)
    for dia, celda in calendario.celdas_mes(2027, mes):
        assert celda.dentro_de(zona)
        if not dia:
            continue
        fiesta = fiestas.get(date(2027, mes, dia))
        m = calendario.maquetar_celda(celda, fiesta, (tamano,))
        assert m.cabe, (mes, dia)
        cajas = [c for c in (m.numero, m.qr, m.leyenda, m.etiqueta) if c is not None]
        for caja in cajas:
            assert caja.dentro_de(celda), (mes, dia, caja)
        for i, a in enumerate(cajas):
            for b in cajas[i + 1 :]:
                assert not a.cruza(b), (mes, dia, a, b)


def test_cubrir_llena_el_lienzo(tmp_path):
    ruta = tmp_path / "vertical.png"
    Image.new("RGBA", (330, 510), (255, 0, 0, 255)).save(ruta)
    img = calendario.cubrir(ruta)
    assert img.size == (calendario.ANCHO, calendario.ALTO)
    assert img.getpixel((0, 0)) == (255, 0, 0)
    assert img.getpixel((calendario.ANCHO - 1, calendario.ALTO - 1)) == (255, 0, 0)


def test_pagina_mes_tamano_printful_y_qr_en_su_sitio(fiestas):
    pagina = calendario.pagina_mes(2027, 12, None, fiestas)
    assert pagina.size == (3772, 5250)
    celda = dict(calendario.celdas_mes(2027, 12))[12]
    m = calendario.maquetar_celda(celda, fiestas[date(2027, 12, 12)])
    recorte = pagina.crop((round(m.qr.x0), round(m.qr.y0), round(m.qr.x1), round(m.qr.y1)))
    assert recorte.tobytes() == calendario.imagen_qr(URL).tobytes()
