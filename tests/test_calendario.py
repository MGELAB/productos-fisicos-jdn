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
    assert sum(f.qr for f in fiestas.values()) == 61


def test_cargar_fiestas_rechaza_fechas_repetidas(tmp_path):
    e = {"fecha": "2027-12-12", "etiqueta": "x", "rango": "F", "qr": False}
    archivo = tmp_path / "f.json"
    archivo.write_text(json.dumps({"fiestas": [e, e]}), encoding="utf-8")
    with pytest.raises(ValueError):
        calendario.cargar_fiestas(archivo)


def test_qr_tamano_y_colores():
    img = calendario.imagen_qr(URL)
    # Versión 4 (33 módulos) + 2 módulos de silencio por lado, a 5 px por módulo: 185 px (0.62″).
    assert calendario.PX_MODULO == 5 and calendario.ZONA_SILENCIO == 2
    assert img.size == ((33 + 2 * calendario.ZONA_SILENCIO) * calendario.PX_MODULO,) * 2 == (185, 185)
    assert img.width >= 0.6 * 300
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
    # ≥ 6.5 pt a 300 DPI (27 px)
    assert calendario.tamano_etiqueta_anio(2027, fiestas) >= calendario.TAM_ETIQUETA_MIN >= 6.5 * 300 / 72 - 0.1


@pytest.mark.parametrize("mes", range(1, 13))
def test_celdas_sin_encimar_y_dentro_de_la_zona(mes, fiestas):
    tamano = calendario.tamano_etiqueta_anio(2027, fiestas)
    x0, _, x1, y1 = calendario.SEGURO
    zona = calendario.Caja(x0, calendario.geometria_mes(2027, mes).panel[1], x1, y1)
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


@pytest.mark.parametrize("filas", [5, 6])
def test_medidas_del_panel_y_la_cuadricula(filas):
    g = calendario.geometria(filas)
    assert g.fraccion_corte <= calendario.ALTO_PANEL_MAX
    assert 210 <= g.alto_fila <= 225
    assert g.panel[3] <= calendario.CORTE[3]  # el panel no se sale del corte
    assert g.panel[0] > calendario.CORTE[0] and g.panel[2] < calendario.CORTE[2]
    assert g.panel[1] < g.y_titulo - calendario.TAM_TITULO * 0.73 < g.y_cabecera < g.y_rejilla
    assert g.y_fin_rejilla < calendario.Y_PIE < calendario.Y_LOGO


def test_meses_de_cinco_semanas_tapan_menos():
    assert calendario.geometria(5).panel[1] > calendario.geometria(6).panel[1]
    assert calendario.geometria(6).fraccion_corte <= 0.32
    assert calendario.geometria(5).fraccion_corte <= 0.29


def test_logo_bajo_la_cuadricula_y_en_zona_segura():
    logo = calendario.caja_logo()
    x0, y0, x1, y1 = calendario.SEGURO
    assert logo.dentro_de(calendario.Caja(x0, y0, x1, y1))
    assert logo.y0 > calendario.Y_PIE > calendario.Y_FIN_REJILLA
    assert logo.x1 - logo.x0 >= 0.9 * 300
    assert abs((logo.x0 + logo.x1) / 2 - (calendario.X0 + calendario.X1) / 2) <= 1
    assert calendario.LOGO.exists()


def test_icono_audifonos():
    icono = calendario.icono_audifonos(35)
    assert icono.size == (35, 35) and icono.mode == "RGBA"
    alfa = icono.getchannel("A")
    assert alfa.getextrema() == (0, 255)
    # Dos orejeras abajo y hueco en medio.
    assert alfa.getpixel((4, 30)) > 200 and alfa.getpixel((30, 30)) > 200 and alfa.getpixel((17, 30)) == 0


def test_qr_a_la_derecha_y_audifonos_junto_al_qr(fiestas):
    celda = dict(calendario.celdas_mes(2027, 5))[2]  # mayo tiene 6 filas
    m = calendario.maquetar_celda(celda, fiestas[date(2027, 5, 2)])
    assert m.qr.x1 - m.qr.x0 >= 0.6 * 300  # con la zona de silencio
    assert m.qr.x1 > celda.x1 - 10 and m.numero.x0 < celda.x0 + 20
    assert m.leyenda.x1 <= m.qr.x0 and m.qr.x0 - m.leyenda.x1 <= 10  # audífonos pegados al QR
    assert m.etiqueta.x1 <= m.qr.x0 and m.etiqueta.y0 >= m.numero.y1
    assert celda.y1 - celda.y0 >= 210


def test_domingos_con_santo_llevan_el_domingo_y_el_qr(fiestas):
    for d, etiqueta in [
        (date(2027, 5, 2), "VI Domingo de Pascua"),
        (date(2027, 7, 25), "XVII Domingo del T. Ordinario"),
        (date(2027, 9, 5), "XXIII Domingo del T. Ordinario"),
        (date(2027, 10, 17), "XXIX Domingo del T. Ordinario"),
    ]:
        assert d.weekday() == 6
        assert fiestas[d].etiqueta == etiqueta and fiestas[d].rango == "T" and fiestas[d].qr


def test_los_61_qr_impresos_se_decodifican(fiestas):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    detector = cv2.QRCodeDetector()
    tamano = calendario.tamano_etiqueta_anio(2027, fiestas)
    leidos = 0
    for mes in range(1, 13):
        pagina = calendario.pagina_mes(2027, mes, None, fiestas, tamano_etiqueta=tamano)
        for dia, celda in calendario.celdas_mes(2027, mes):
            f = fiestas.get(date(2027, mes, dia)) if dia else None
            if f is None or not f.qr:
                continue
            m = calendario.maquetar_celda(celda, f, (tamano,))
            recorte = pagina.crop((round(m.qr.x0) - 6, round(m.qr.y0) - 6, round(m.qr.x1) + 6, round(m.qr.y1) + 6))
            texto, _, _ = detector.detectAndDecode(np.array(recorte.convert("L")))
            assert texto == f.url, (mes, dia)
            leidos += 1
    assert leidos == 61
