"""El README y la configuración real: que los enlaces, las imágenes y los grupos estén completos."""
import re
from collections import Counter
from decimal import Decimal as D

import correr
from canasta import readme

PRODUCTOS = correr.leer_csv(correr.RAIZ / "config/productos.csv")
PUBLICACIONES = correr.leer_csv(correr.RAIZ / "config/publicaciones.csv")


def test_configuracion_completa():
    nombres = {p["producto"] for p in PRODUCTOS}
    assert len(nombres) == len(PRODUCTOS)
    assert {p["producto"] for p in PUBLICACIONES} == nombres
    assert max(Counter(p["publicacion_id"] for p in PUBLICACIONES).values()) == 1
    assert {p["tienda"] for p in PUBLICACIONES} == set(readme.TIENDAS)
    assert all((readme.DIBUJOS / f"{p['dibujo']}.svg").exists() for p in PRODUCTOS)
    for p in PRODUCTOS:  # lo que pide una canasta tiene que estar entre las cantidades que calcula gold
        assert {p["cantidad_canasta"], p["cantidad_grupo"]} - {""} <= set(p["cantidades"].split()), p["producto"]


def test_grupos_de_cinco_y_diez_cuadros():
    assert Counter(p["grupo"] for p in PRODUCTOS if p["grupo"]) == {g: 5 for g in readme.GRUPOS}
    assert sorted(int(p["orden_cuadro"]) for p in PRODUCTOS if p["orden_cuadro"]) == list(range(1, 11))


def test_enlaces_e_imagenes_del_readme(tmp_path):
    motor, _, _ = correr.correr(sin_red=True)
    _, productos = correr.preparar(motor, correr.RAIZ)
    readme.escribir(motor, tmp_path / "README.md", productos)
    texto = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "{{" not in texto
    titulos = {readme.ancla(t) for t in re.findall(r"^#+ (.+)$", texto, re.M)}
    assert set(re.findall(r"\]\((#[^)]+)\)", texto)) <= titulos
    for ruta in re.findall(r'(?:src="|\]\()(?!https?:|#)([^")]+)', texto):
        assert (correr.RAIZ / ruta).exists(), ruta
    assert [texto.count(f"| {t} |") for t in ("Llevas", "Producto", "Grupo", "1 unidad")] == [10, 5, 1, 1]
    assert ".webp" not in texto  # los precios van en texto, para que cambien en cada carga


def test_totales_de_un_grupo():
    fila = lambda costo, pct: {"costo": costo, "completa": costo is not None, "pct_mas_caro": pct}
    canasta = {"Makro": fila(None, None), "Plaza Vea": fila(D("118.00"), D("7.9")), "Metro": fila(D("109.40"), D("0.0")),
               "Tottus": fila(D("109.44"), D("0.0")), "Wong": fila(D("109.40"), D("0.0"))}
    assert [c.replace("\u00a0", " ") for c in readme.totales(canasta, {"Makro": 4}, 5)] == [
        "—<br><sub>tiene 4 de 5</sub>", "118.00<br><sub>+7.9 %</sub>", "🟢 <b>109.40</b>", "109.44<br><sub>+0.0 %</sub>", "🟢 <b>109.40</b>"]


def test_celda_dice_por_que_no_hay_precio():
    fila = {"costo_total": None, "cantidad": 1}
    celdas = [readme.celda(fila, False, None), readme.celda(fila, True, None, agotado=True),
              readme.celda(fila, True, None), readme.celda(fila, True, (6, D("3.82")))]
    assert [re.search("<sub>(.+)</sub>", c)[1].replace("\u00a0", " ") for c in celdas] == [
        "no está en su web", "agotado", "sin dato hoy", "solo pack de 6"]


def test_precio_en_nombra_a_todas_las_que_empatan():
    costos = {"Wong": D("14.50"), "Metro": D("14.50"), "Makro": D("10.90")}
    assert readme.precio_en(costos, max).replace("\u00a0", " ") == "S/ 14.50 en Metro y Wong"
    assert readme.precio_en({}, min) == "sin dato"
