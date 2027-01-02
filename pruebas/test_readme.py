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
    assert texto.count("| Llevas |") == 10


def test_resumen_de_grupos():
    fila = lambda tienda, costo, pct: {"grupo": "Limpieza", "tienda": tienda, "costo": costo, "completa": costo is not None, "pct_mas_caro": pct}
    filas = [fila("Wong", D("109.40"), D("0.0")), fila("Metro", D("109.40"), D("0.0")), fila("Tottus", D("130.30"), D("19.1")), fila("Makro", None, None)]
    ultima = readme.resumen_de_grupos(filas).splitlines()[-1]
    assert ultima == "| **Limpieza** | Metro y Wong<br>S/\u00a0109.40 | Tottus<br>S/\u00a0130.30 <sub>(+19.1\u00a0%)</sub> |"
    assert "sin datos completos" in readme.resumen_de_grupos([fila("Makro", None, None)])
