"""Comprueba que scripts/fiestas-2027.json coincide con los documentos de MAT-89."""

import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import calendario  # noqa: E402

MD = RAIZ / "docs/calendario/fiestas-liturgicas-2027.md"
TSV = RAIZ / "docs/calendario/enlaces-spotify-2027.tsv"
JSON = RAIZ / "scripts/fiestas-2027.json"
URL_SPOTIFY = re.compile(r"^https://open\.spotify\.com/episode/[A-Za-z0-9]{22}$")
DIAS = {"Lun": 0, "Mar": 1, "Mié": 2, "Jue": 3, "Vie": 4, "Sáb": 5, "Dom": 6}


def filas_md() -> dict[date, tuple[str, str, bool]]:
    """{fecha: (día de la semana, celebración, lleva QR)} de las tablas del .md."""
    filas = {}
    mes = None
    for linea in MD.read_text(encoding="utf-8").splitlines():
        if linea.startswith("## "):
            titulo = linea[3:].strip()
            mes = calendario.MESES.index(titulo) + 1 if titulo in calendario.MESES else None
            continue
        m = re.match(r"^\| (\w+) (\d+) \|(.*)\|$", linea)
        if mes and m:
            celdas = [c.strip() for c in m.group(3).split("|")]
            filas[date(2027, mes, int(m.group(2)))] = (m.group(1), celdas[0], celdas[-1] == "QR")
    return filas


@pytest.fixture(scope="module")
def md():
    return filas_md()


@pytest.fixture(scope="module")
def entradas():
    return {date.fromisoformat(e["fecha"]): e for e in json.loads(JSON.read_text(encoding="utf-8"))["fiestas"]}


@pytest.fixture(scope="module")
def tsv():
    with TSV.open(encoding="utf-8") as f:
        return {r["fecha"]: r for r in csv.DictReader(f, delimiter="\t")}


def test_md_tiene_dias_de_semana_correctos(md):
    assert len(md) > 50
    for fecha, (dia, _, _) in md.items():
        assert fecha.weekday() == DIAS[dia], fecha


def test_mismas_fechas_que_el_md(md, entradas):
    assert set(entradas) == set(md)


def test_todo_dia_con_qr_tiene_url(md, entradas):
    con_qr = [fecha for fecha, (_, _, qr) in md.items() if qr]
    assert con_qr
    for fecha in con_qr:
        e = entradas[fecha]
        assert e["qr"] is True, fecha
        assert URL_SPOTIFY.match(e["url"]), (fecha, e["url"])
        assert e["podcast"], fecha


def test_dias_sin_qr_no_llevan_url(md, entradas):
    for fecha, (_, _, qr) in md.items():
        if not qr:
            assert entradas[fecha]["qr"] is False
            assert "url" not in entradas[fecha]


def test_urls_coinciden_con_el_tsv(entradas, tsv):
    for fecha, e in entradas.items():
        if e["qr"]:
            assert e["url"] == tsv[fecha.strftime("%m-%d")]["url"], fecha


def test_todas_las_urls_del_tsv_son_de_episodio(tsv):
    assert len(tsv) == 63
    for clave, fila in tsv.items():
        assert URL_SPOTIFY.match(fila["url"]), clave


def test_etiquetas_cortas_y_rangos_validos(entradas):
    for fecha, e in entradas.items():
        assert 0 < len(e["etiqueta"]) <= 30, fecha  # «XXIII Domingo del T. Ordinario»
        assert len(e.get("nota", "")) <= 29, fecha
        assert e["rango"] in {"S", "F", "M", "T", "otro"}, fecha


def test_rango_coincide_con_el_md(md, entradas):
    for fecha, (_, celebracion, _) in md.items():
        m = re.search(r"\(([SFMT])\b", celebracion)
        if m:
            assert entradas[fecha]["rango"] == m.group(1), fecha


def test_fiestas_moviles_coinciden_con_pascua(entradas):
    etiquetas = {e["etiqueta"]: fecha for fecha, e in entradas.items()}
    moviles = {nombre: fecha for fecha, nombre in calendario.fiestas_moviles(2027).items()}
    for nombre in ("Miércoles de Ceniza", "Domingo de Ramos", "Viernes Santo", "Pentecostés"):
        assert etiquetas[nombre] == moviles[nombre]
    assert etiquetas["Domingo de Resurrección"] == moviles["Pascua"]
