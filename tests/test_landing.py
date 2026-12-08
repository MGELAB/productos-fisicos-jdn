"""Reglas que el bloque debe cumplir para sobrevivir al editor de Beamly (ver MGELAB/diciembre, ADR 0002)."""

import importlib.util
import re
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / "web" / "calendario-2027" / "build.py"
spec = importlib.util.spec_from_file_location("build_landing", RUTA)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

R = build.construir()
EMBED = R["embed"]
CORTE = EMBED.index("<script>")
HTML = EMBED[:CORTE]
SCRIPT = EMBED[CORTE:]


def test_raiz_versionada_y_css_dentro_del_script():
    assert re.fullmatch(r"cg[0-9a-f]{6}", R["raiz"])
    assert f'id="{R["raiz"]}"' in HTML
    assert f"#{R['raiz']} :where(:not(svg,svg *)){{all:revert}}" in SCRIPT
    assert "__CSS__" not in SCRIPT and "__ROOT__" not in EMBED


def test_style_solo_con_valores_literales():
    estilo = re.search(r"<style>(.*?)</style>", HTML, flags=re.S).group(1)
    assert "var(" not in estilo
    assert len(estilo) < 1024


def test_sin_estilos_en_linea_ni_enlaces_con_almohadilla():
    assert "style=" not in HTML
    assert 'href="#' not in HTML


def test_botones_vacios_con_texto_en_data():
    botones = re.findall(r"<button([^>]*)>(.*?)</button>", HTML, flags=re.S)
    assert botones
    for atributos, contenido in botones:
        assert contenido.strip() == ""
        assert "data-cg-b=" in atributos


def test_imagenes_con_alt_de_respaldo():
    imgs = re.findall(r"<img[^>]*>", HTML)
    assert len(imgs) == len(build.GALERIA) + 4
    for i in imgs:
        assert "data-cg-alt=" in i


def test_sin_elementos_que_el_editor_puede_alterar():
    for etiqueta in ("<details", "<summary", "<table", "<output", "<link", "<form"):
        assert etiqueta not in HTML


def test_todos_los_botones_de_compra_van_al_checkout():
    enlaces = re.findall(r'<a [^>]*data-cg-comprar[^>]*href="([^"]+)"', HTML)
    assert len(enlaces) >= 5
    assert all(e == "https://81nvqe-w1.myshopify.com/cart/68650386718949:1" for e in enlaces)
