import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import calendario  # noqa: E402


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


def test_semanas_empiezan_bien():
    # 1 de enero de 2027 es viernes.
    domingo = calendario.semanas(2027, 1, empieza_domingo=True)
    assert domingo[0] == [0, 0, 0, 0, 0, 1, 2]
    lunes = calendario.semanas(2027, 1, empieza_domingo=False)
    assert lunes[0] == [0, 0, 0, 0, 1, 2, 3]
    assert max(max(s) for s in domingo) == 31


def test_cargar_fiestas_ignora_notas(tmp_path):
    archivo = tmp_path / "f.json"
    archivo.write_text(json.dumps({"_nota": "x", "12-12": "Guadalupe"}), encoding="utf-8")
    f = calendario.cargar_fiestas(2027, archivo)
    assert f[date(2027, 12, 12)] == "Guadalupe"
    assert date(2027, 3, 28) in f


def test_pagina_mes_tamano_printful():
    pagina = calendario.pagina_mes(2027, 12, None, {}, empieza_domingo=True)
    assert pagina.size == (3772, 5250)
