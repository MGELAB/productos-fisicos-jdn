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


def test_style_completo_sin_variables():
    # La hoja va también en <style> (Beamly la sirve con la página, antes de que corra el script),
    # sin var(): el editor de Beamly pierde las declaraciones abreviadas que las usan.
    estilo = re.search(r"<style>(.*?)</style>", HTML, flags=re.S).group(1)
    assert "var(" not in estilo and "--" not in estilo.replace("-->", "")
    assert f"#{R['raiz']} .cg-hero{{" in estilo


def test_sin_estilos_en_linea_ni_enlaces_con_almohadilla():
    assert "style=" not in HTML
    assert 'href="#' not in HTML


def test_sin_button_y_con_botones_accesibles():
    # Beamly vacía los <button> al guardar: se usan <span role="button"> con su texto.
    assert "<button" not in HTML
    botones = re.findall(r'<span role="button" tabindex="0"[^>]*>([^<]+)</span>', HTML)
    assert len(botones) == 3 and all(b.strip() for b in botones)


def test_imagenes_con_alt_de_respaldo():
    imgs = re.findall(r"<img[^>]*>", HTML)
    assert len(imgs) == 4  # portada y mockups; las ilustraciones van como fondo
    for i in imgs:
        assert "data-cg-alt=" in i


def test_sin_elementos_que_el_editor_puede_alterar():
    for etiqueta in ("<details", "<summary", "<table", "<output", "<link", "<form"):
        assert etiqueta not in HTML


def test_todos_los_botones_de_compra_van_al_checkout():
    enlaces = re.findall(r'<a [^>]*data-cg-comprar[^>]*href="([^"]+)"', HTML)
    assert len(enlaces) >= 5
    assert all(e == "https://81nvqe-w1.myshopify.com/cart/68650386718949:1" for e in enlaces)


def test_ilustraciones_protegidas():
    """Las imágenes no reciben clic ni pulsación larga (sin «Guardar imagen»), también sin script."""
    css = (RUTA.parent / "src" / "landing.css").read_text(encoding="utf-8")
    regla = re.search(r"#R img \{[^}]*pointer-events: none[^}]*\}", css)
    assert regla and "-webkit-touch-callout: none" in regla.group(0)
    assert '"contextmenu"' in (RUTA.parent / "src" / "landing.js").read_text(encoding="utf-8")


def test_ilustraciones_como_fondo_y_no_como_img():
    """Sin <img> en la galería, para que no exista «Guardar imagen»; cada mes con su fondo en el <style>."""
    estilo = EMBED[EMBED.index("<style>") : EMBED.index("</style>")]
    assert HTML.count('class="cg-arte cg-arte-') == len(build.GALERIA)
    for _, archivo, _ in build.GALERIA:
        assert f"{archivo}-360.jpg" in estilo and f"{archivo}-540.jpg" in estilo
        assert f"{archivo}-" not in HTML.replace(estilo, "").split("<script>")[0]
