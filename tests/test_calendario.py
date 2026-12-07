import json
import sys
from datetime import date
from pathlib import Path

import pytest
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import calendario  # noqa: E402
import composicion  # noqa: E402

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


def test_todos_los_qr_miden_185(fiestas):
    assert {calendario.lado_qr(f.url) for f in fiestas.values() if f.qr} == {calendario.LADO_QR}


def test_tamano_etiqueta_legible(fiestas):
    # ≥ 6.5 pt a 300 DPI (27 px)
    assert calendario.tamano_etiqueta_anio(2027, fiestas) >= calendario.TAM_ETIQUETA_MIN >= 6.5 * 300 / 72 - 0.1


@pytest.fixture(scope="module")
def artes():
    return {a.mes: a for a in composicion.cargar_artes(RAIZ / "scripts/arte-2027.json").values()}


@pytest.fixture(scope="module")
def elecciones(fiestas, artes):
    """La disposición de cada mes con la configuración real de su ilustración (sin el archivo)."""
    return {
        m: calendario.elegir_disposicion(2027, m, fiestas, calendario.colocacion_de(artes[m])) for m in range(1, 13)
    }


def _cajas_sin_encimar(m, celda, contexto):
    cajas = [c for c in (m.numero, m.qr, m.leyenda, m.etiqueta) if c is not None]
    for caja in cajas:
        assert caja.dentro_de(celda), (contexto, caja)
    for i, a in enumerate(cajas):
        for b in cajas[i + 1 :]:
            assert not a.cruza(b), (contexto, a, b)


@pytest.mark.parametrize("mes", range(1, 13))
def test_celdas_sin_encimar_y_dentro_de_la_zona(mes, fiestas, elecciones):
    tamano = calendario.tamano_etiqueta_anio(2027, fiestas)
    e = elecciones[mes]
    x0, _, x1, y1 = calendario.SEGURO
    zona = calendario.Caja(x0, e.geometria.panel[1], x1, y1)
    for dias, celda in calendario.celdas_mes(2027, mes, fiestas, e.disposicion, tope=e.tope):
        assert celda.dentro_de(zona)
        if len(dias) == 1:
            m = calendario.maquetar_celda(celda, fiestas.get(date(2027, mes, dias[0])), (tamano,))
            assert m.cabe, (mes, dias)
            _cajas_sin_encimar(m, celda, (mes, dias))
        elif len(dias) == 2:
            fs = tuple(fiestas.get(date(2027, mes, d)) for d in dias)
            p = calendario.maquetar_partida(celda, fs)
            assert p.cabe, (mes, dias)
            for m, f in zip(p.dias, fs, strict=True):
                _cajas_sin_encimar(m, celda, (mes, dias))
                assert m.tamano_etiqueta >= calendario.TAM_ETIQUETA_MIN or f is None
                assert (m.qr is not None) == bool(f and f.qr)
            a, b = p.dias
            for ca in (a.numero, a.qr, a.leyenda, a.etiqueta):
                for cb in (b.numero, b.qr, b.leyenda, b.etiqueta):
                    if ca is not None and cb is not None and ca is not cb:
                        assert not ca.cruza(cb), (mes, dias, ca, cb)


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
    celda = dict(calendario.celdas_mes(2027, 12, fiestas))[(12,)]
    m = calendario.maquetar_celda(celda, fiestas[date(2027, 12, 12)])
    recorte = pagina.crop((round(m.qr.x0), round(m.qr.y0), round(m.qr.x1), round(m.qr.y1)))
    assert recorte.tobytes() == calendario.imagen_qr(URL).tobytes()


def test_sin_logo_de_jdn_y_pie_en_la_linea_del_titulo():
    assert not hasattr(calendario, "LOGO") and not hasattr(calendario, "caja_logo")
    g = calendario.geometria((calendario.ALTO_FILA,) * 5)
    # El pie va a la derecha del título, en la misma línea: no ocupa alto propio.
    assert calendario.X0 + 6 + calendario.ancho_titulo(2027, 9) + 80 < calendario.X1 - 6 - calendario.ancho_pie()
    assert g.y_titulo < g.y_cabecera < g.y_rejilla
    assert g.y_rejilla - g.panel[1] == calendario.ENCABEZADO <= 104
    # Legible: título ≥ 56 px (≈ 13.5 pt) y DOM…SÁB ≥ 26 px.
    assert calendario.TAM_TITULO >= 56 and calendario.TAM_CABECERA >= 26


def test_encabezado_identico_en_los_12_meses(elecciones):
    """El cliente pidió que todos los meses lleven el mismo encabezado (sin título en las celdas)."""
    assert not hasattr(calendario, "caja_titulo_en_celdas")
    assert "titulo_en_celdas" not in calendario.Disposicion.__dataclass_fields__
    for m, e in elecciones.items():
        g = e.geometria
        relativo = (g.y_titulo - g.panel[1], g.y_cabecera - g.panel[1], g.y_rejilla - g.panel[1])
        assert relativo == (
            calendario.MARGEN_SUP + calendario.ALTO_MAYUS_TITULO,
            calendario.MARGEN_SUP + calendario.ALTO_MAYUS_TITULO + calendario.SEP_TITULO_CABECERA,
            calendario.ENCABEZADO,
        ), m


@pytest.mark.parametrize("filas", [4, 5, 6])
def test_medidas_del_panel_y_la_cuadricula(filas):
    g = calendario.geometria((calendario.ALTO_FILA,) * filas)
    assert calendario.ALTO_FILA == 191 == calendario.LADO_QR + 2 * calendario.MARGEN_QR
    assert all(a == calendario.ALTO_FILA for a in g.altos)
    # Ya no llega a sangre: termina 30 px bajo la última fila, el mismo acolchado que a los lados, y
    # debajo queda a la vista la ilustración (120 px dentro del corte).
    assert calendario.ACOLCHADO_PANEL == calendario.X0 - g.panel[0] == g.panel[2] - calendario.X1 == 30
    assert g.panel[3] == calendario.Y_FIN_PANEL == g.y_fin_rejilla + 30 == 5056
    assert calendario.CORTE[3] - 1 - g.panel[3] == 120
    assert g.panel[0] > calendario.CORTE[0] and g.panel[2] < calendario.CORTE[2]
    assert g.y_fin_rejilla <= calendario.SEGURO[3]
    assert g.fraccion_corte <= {4: 0.2, 5: 0.238, 6: 0.276}[filas]


def test_margen_inferior_de_medio_pulgada():
    """Cliente: «subir un poco … los días, para que no queden tan al filo de abajo»."""
    assert calendario.MARGEN_INFERIOR == 150  # 0.5″ a 300 DPI
    assert calendario.Y_FIN_REJILLA == 5026 == calendario.CORTE[3] - 1 - 150


def test_casi_cuadradas_el_panel_sube_hasta_el_arte():
    g = calendario.geometria((calendario.ALTO_FILA,) * 5, tope=3650)
    assert g.panel[1] == 3650 and g.y_fin_rejilla == calendario.Y_FIN_REJILLA
    assert sum(g.altos) == pytest.approx(g.y_fin_rejilla - g.y_rejilla) and g.altos[0] > calendario.ALTO_FILA


def test_semanas_partidas():
    assert calendario.semanas_dispuestas(2027, 2, partir=True)[-1] == [
        (21, 28),
        (22,),
        (23,),
        (24,),
        (25,),
        (26,),
        (27,),
    ]
    mayo = calendario.semanas_dispuestas(2027, 5, partir=True)
    assert len(mayo) == 5 and mayo[-1][:3] == [(23, 30), (24, 31), (25,)]
    assert len(calendario.semanas_dispuestas(2027, 1, partir=True)) == 5


def test_celda_partida_con_un_qr(fiestas):
    celda = calendario.Caja(0, 0, (calendario.X1 - calendario.X0) / 7, calendario.ALTO_FILA)
    # 22/29 de septiembre: el QR es del 29 (abajo); los audífonos, junto a su número.
    p = calendario.maquetar_partida(celda, (None, fiestas[date(2027, 9, 29)]))
    arriba, abajo = p.dias
    assert p.cabe and arriba.qr is None and abajo.qr is not None
    assert abajo.qr.x1 - abajo.qr.x0 == 185 and abajo.qr.x1 > celda.x1 - 10
    assert abajo.leyenda.y0 >= abajo.zona.y0 and abajo.leyenda.x1 <= abajo.qr.x0
    assert abs(abajo.leyenda.y0 - abajo.numero.y0) <= 5
    assert arriba.numero.y1 <= p.separador[1] <= abajo.numero.y0


def test_celda_partida_con_dos_qr(fiestas):
    ancho = (calendario.X1 - calendario.X0) / 7
    celda = calendario.Caja(0, 0, ancho, calendario.ALTO_FILA_DOBLE)
    p = calendario.maquetar_partida(celda, (fiestas[date(2027, 5, 23)], fiestas[date(2027, 5, 30)]))
    a, b = p.dias
    assert p.cabe and a.qr is not None and b.qr is not None
    assert a.qr.x1 <= p.separador[0] <= b.qr.x0  # cada QR en su mitad, bajo su número
    for d in (a, b):
        assert d.qr.y0 > d.etiqueta.y1 and d.zona.x0 <= d.numero.x0 < d.qr.x0
    g = calendario.geometria_mes(2027, 5, fiestas, calendario.Disposicion(partir=True))
    assert g.altos[-1] == calendario.ALTO_FILA_DOBLE and g.altos[0] == calendario.ALTO_FILA


def test_disposiciones_elegidas(elecciones):
    D = calendario.Disposicion
    assert elecciones[1].disposicion == D(partir=True)  # enero: no puede subir; «24/31»
    assert elecciones[2].disposicion.partir and elecciones[2].geometria.filas == 4
    assert 0 < elecciones[2].disposicion.desplazamiento <= 220
    assert elecciones[9].disposicion == D(partir=True)
    assert elecciones[5].disposicion == D(partir=True)  # mayo: 6 semanas y no puede subir; «23/30», «24/31»
    for m in (3, 4, 6, 7, 8, 10, 11, 12):
        assert elecciones[m].disposicion == D()
    for m, e in elecciones.items():
        assert e.geometria.y_fin_rejilla == calendario.Y_FIN_REJILLA, m
        assert calendario.PANEL_X == (e.geometria.panel[0], e.geometria.panel[2]), m


def test_mayo_sin_velo_igual_que_los_demas(elecciones, artes):
    """Cliente: «sin el box con transparencia para que quede igualita a las demás»."""
    e = elecciones[5]
    col = calendario.colocacion_de(artes[5])
    g = e.geometria
    assert artes[5].archivo == "mayo_sin_velo.png"
    # Panel flotante como en los demás meses, con las celdas partidas «23/30» y «24/31».
    assert (g.panel[0], g.panel[2], g.panel[3]) == (*calendario.PANEL_X, calendario.Y_FIN_PANEL)
    assert g.filas == 5 and g.altos == (calendario.ALTO_FILA,) * 4 + (calendario.ALTO_FILA_DOBLE,)
    # Solo queda bajo el panel la punta de los dos botones de rosa (≈ 55 px); no puede subir.
    assert 0 < e.deficit <= 60 and artes[5].bajo_panel
    assert composicion.desplazamiento_maximo(col, calendario.CORTE, calendario.RESPIRO_ARRIBA) == 0


def test_febrero_pancarta_entera_con_aire(elecciones, artes):
    e = elecciones[2]
    col = calendario.colocacion_de(artes[2])
    assert col.y_fin_arte - e.disposicion.desplazamiento + 20 <= e.geometria.panel[1]


def test_elegir_sube_la_ilustracion_solo_lo_justo(fiestas):
    arte = composicion.Arte(archivo="x.png", fin_arte=0.83, inicio_arte=0.06, tamano=(3300, 5100))
    col = calendario.colocacion_de(arte)
    e = calendario.elegir_disposicion(2027, 3, fiestas, col)  # marzo: 5 semanas, 1 celda vacía al inicio
    # Sin partir haría falta subir más de lo permitido: parte y sube lo justo.
    assert e.deficit == 0 and e.disposicion.partir and e.disposicion.desplazamiento > 0
    assert col.y_fin_arte - e.disposicion.desplazamiento + calendario.HOLGURA_ARTE <= e.geometria.panel[1]
    assert e.disposicion.desplazamiento <= composicion.desplazamiento_maximo(col, calendario.CORTE, 0.012)
    # Si no basta con nada, la que menos tapa, y el déficit lo dice.
    imposible = calendario.colocacion_de(composicion.Arte(archivo="y.png", fin_arte=1.0, tamano=(3300, 5100)))
    assert calendario.elegir_disposicion(2027, 3, fiestas, imposible).deficit > 0
    # Si basta con subir, sube antes que partir celdas (el cliente pidió «subir todo»).
    poco_arte = composicion.Arte(archivo="z.png", fin_arte=0.78, inicio_arte=0.06, tamano=(3300, 5100))
    poco = calendario.colocacion_de(poco_arte)
    e = calendario.elegir_disposicion(2027, 3, fiestas, poco)
    assert not e.disposicion.partir and e.disposicion.desplazamiento > 0 and e.deficit == 0


def test_icono_audifonos():
    icono = calendario.icono_audifonos(35)
    assert icono.size == (35, 35) and icono.mode == "RGBA"
    alfa = icono.getchannel("A")
    assert alfa.getextrema() == (0, 255)
    # Dos orejeras abajo y hueco en medio.
    assert alfa.getpixel((4, 30)) > 200 and alfa.getpixel((30, 30)) > 200 and alfa.getpixel((17, 30)) == 0


def test_qr_a_la_derecha_y_audifonos_junto_al_qr(fiestas):
    celda = dict(calendario.celdas_mes(2027, 5, fiestas))[(2,)]
    m = calendario.maquetar_celda(celda, fiestas[date(2027, 5, 2)])
    assert m.qr.x1 - m.qr.x0 >= 0.6 * 300  # con la zona de silencio
    assert m.qr.x1 > celda.x1 - 10 and m.numero.x0 < celda.x0 + 20
    assert m.leyenda.x1 <= m.qr.x0 and m.qr.x0 - m.leyenda.x1 <= 10  # audífonos pegados al QR
    assert m.etiqueta.x1 <= m.qr.x0 and m.etiqueta.y0 >= m.numero.y1
    assert celda.y1 - celda.y0 == calendario.ALTO_FILA


def test_domingos_con_santo_llevan_el_domingo_y_el_qr(fiestas):
    for d, etiqueta in [
        (date(2027, 5, 2), "VI Domingo de Pascua"),
        (date(2027, 7, 25), "XVII Domingo del T. Ordinario"),
        (date(2027, 9, 5), "XXIII Domingo del T. Ordinario"),
        (date(2027, 10, 17), "XXIX Domingo del T. Ordinario"),
    ]:
        assert d.weekday() == 6
        assert fiestas[d].etiqueta == etiqueta and fiestas[d].rango == "T" and fiestas[d].qr


def test_los_61_qr_impresos_se_decodifican(fiestas, artes, elecciones):
    """Con la disposición real de cada mes (celdas partidas incluidas)."""
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    detector = cv2.QRCodeDetector()
    tamano = calendario.tamano_etiqueta_anio(2027, fiestas)
    leidos = 0
    for mes in range(1, 13):
        e = elecciones[mes]
        pagina = calendario.pagina_mes(2027, mes, None, fiestas, tamano_etiqueta=tamano, arte=artes[mes])
        for dias, celda in calendario.celdas_mes(2027, mes, fiestas, e.disposicion, tope=e.tope):
            fs = [fiestas.get(date(2027, mes, d)) for d in dias]
            if len(dias) == 1:
                maquetas = [calendario.maquetar_celda(celda, fs[0], (tamano,))]
            elif len(dias) == 2:
                maquetas = list(calendario.maquetar_partida(celda, tuple(fs)).dias)
            else:
                continue
            for m, f in zip(maquetas, fs, strict=True):
                if f is None or not f.qr:
                    continue
                caja = (round(m.qr.x0) - 6, round(m.qr.y0) - 6, round(m.qr.x1) + 6, round(m.qr.y1) + 6)
                texto, _, _ = detector.detectAndDecode(np.array(pagina.crop(caja).convert("L")))
                assert texto == f.url, (mes, dias)
                leidos += 1
    assert leidos == 61


def test_guardar_png_comprime_al_maximo_si_pasa_del_limite(tmp_path):
    ruido = Image.effect_noise((300, 300), 60).convert("RGB")
    normal = calendario.guardar_png(ruido, tmp_path / "a.png")
    comprimido = calendario.guardar_png(ruido, tmp_path / "b.png", limite=normal - 1)
    assert comprimido <= normal
    with Image.open(tmp_path / "b.png") as b:
        assert b.tobytes() == ruido.tobytes() and round(b.info["dpi"][0]) == 300
