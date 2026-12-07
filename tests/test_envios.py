import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import envios

PESO = 1.68


def test_costo_printful():
    assert envios.costo_printful("US Zone", 1) == 9.19  # 8.79 + recargo de temporada 0.40
    assert envios.costo_printful("US Zone", 3) == 15.19
    assert envios.costo_printful("Worldwide Zone", 2) == 55.79


def test_tramos_no_se_solapan_y_contienen_su_peso():
    t = envios.tramos(PESO, 10)
    assert len(t) == 10
    for (n, lo, hi), (_, lo2, _) in zip(t, t[1:], strict=False):
        assert lo <= n * PESO <= hi
        assert hi < lo2


def test_tramos_sin_peso_falla():
    with pytest.raises(ValueError):
        envios.tramos(0)


def _metodos_desde_nuevos(zona):
    salida = []
    for m in envios.metodos_nuevos(zona, PESO, "OUNCES"):
        salida.append(
            {
                "active": True,
                "precio": float(m["rateDefinition"]["price"]["amount"]),
                "condiciones": [
                    {"campo": "TOTAL_WEIGHT", "operador": c["operator"], "valor": c["criteria"]["value"]}
                    for c in m["weightConditionsToCreate"]
                ],
            }
        )
    return salida


@pytest.mark.parametrize("zona", list(envios.TARIFAS_PRINTFUL))
def test_tarifas_nuevas_nunca_pierden(zona):
    assert envios.verificar_zona(zona, _metodos_desde_nuevos(zona), PESO) == []


def test_tarifa_fija_actual_pierde_con_varios_calendarios():
    fija = [{"active": True, "precio": 9.19, "condiciones": []}]
    problemas = envios.verificar_zona("US Zone", fija, PESO)
    assert problemas and "2 calendario(s)" in problemas[0]


def test_mas_de_diez_no_tiene_tarifa():
    assert envios.tarifa_aplicable(_metodos_desde_nuevos("US Zone"), 11 * PESO) is None


def test_condicion_de_precio_no_cuenta_como_segura():
    m = [
        {
            "active": True,
            "precio": 0.0,
            "condiciones": [{"campo": "TOTAL_PRICE", "operador": "GREATER_THAN_OR_EQUAL_TO", "valor": 50}],
        }
    ]
    assert envios.tarifa_aplicable(m, PESO) is None
