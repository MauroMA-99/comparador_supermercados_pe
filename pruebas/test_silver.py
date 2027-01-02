import json
from decimal import Decimal as D

import pytest

from canasta.silver import Rechazo, compacto, filas_de_precio, leer_tottus, leer_vtex, unidades_en_nombre


def filas(texto, pub, leer=leer_vtex):
    return [(f["cantidad"], f["tipo"], f["precio_total"], f["precio_unidad"], f["precio_tarjeta"])
            for f in filas_de_precio(leer(texto, pub), pub, "2027-01-01", "c1")]


def cambiar(texto, **oferta):
    datos = json.loads(texto)
    datos[0]["items"][0]["sellers"][0]["commertialOffer"].update(oferta)
    return json.dumps(datos)


def test_unidad_suelta(respuesta, pub):
    assert filas(respuesta("metro_fideos_1"), pub("metro-fideos-1")) == [(1, "unidad", D("5.20"), D("5.2000"), None)]


def test_pack_se_convierte_a_precio_por_unidad(respuesta, pub):
    assert filas(respuesta("metro_fideos_3"), pub("metro-fideos-3")) == [(3, "pack", D("14.30"), D("4.7667"), None)]


def test_makro_agrega_el_precio_por_cantidad(respuesta, pub):
    assert filas(respuesta("makro_atun_6"), pub("makro-atun-6")) == [
        (6, "pack", D("33.00"), D("5.5000"), None), (12, "escalon", D("60.00"), D("5.0000"), None)]
    assert filas(respuesta("makro_leche_6"), pub("makro-leche-6"))[1] == (12, "escalon", D("44.56"), D("3.7133"), None)


def test_promocion_lleva_dos(respuesta, pub):
    promo = {"Name": "Tag-p2x9.90|Abarrotes", "Conditions": {"MinimumQuantity": 2, "Parameters": []}, "Effects": {"Parameters": []}}
    texto = cambiar(respuesta("metro_fideos_1"), PromotionTeasers=[promo])
    assert filas(texto, pub("metro-fideos-1"))[1] == (2, "promo", D("9.90"), D("4.9500"), None)


def test_descuento_de_tarjeta_va_aparte(respuesta, pub):
    fila = filas(respuesta("wong_atun_1"), pub("wong-atun-1"))[0]
    assert fila[2] == D("5.90") and fila[4] == D("5.61")  # 5.90 menos 5 %


@pytest.mark.parametrize("texto, id_pub, motivo", [
    ("[]", "metro-fideos-1", "no muestra el producto"),
    ("metro_fideos_3", "metro-fideos-1", "pack distinto"),
    ("plazavea_leche_reconstituida", "plazavea-leche-6", "pack distinto"),
    ("metro_fideos_1", "metro-atun-1", "peso distinto"),
    ("wong_atun_1", "metro-atun-1", "código de barras distinto"),
])
def test_rechaza_lo_que_no_es_el_producto(respuesta, pub, texto, id_pub, motivo):
    with pytest.raises(Rechazo, match=motivo):
        leer_vtex(texto if texto == "[]" else respuesta(texto), pub(id_pub))


def test_rechaza_precio_en_cero(respuesta, pub):
    with pytest.raises(Rechazo, match="sin stock"):
        leer_vtex(cambiar(respuesta("metro_fideos_1"), Price=0), pub("metro-fideos-1"))


def test_tottus_lee_el_precio_vigente(respuesta, pub):
    texto, arroz = respuesta("tottus_arroz_1"), pub("tottus-arroz-1")
    assert filas(texto, arroz, leer_tottus) == [(1, "unidad", D("22.40"), D("22.4000"), None)]
    assert leer_tottus(texto, arroz)["regular"] == D("24.90")  # el precio tachado
    assert filas(respuesta("tottus_fideos_1"), pub("tottus-fideos-1"), leer_tottus)[0][:3] == (1, "unidad", D("4.80"))
    assert filas(respuesta("tottus_leche_6"), pub("tottus-leche-6"), leer_tottus) == [(6, "pack", D("22.60"), D("3.7667"), None)]


def test_tottus_lleva_dos(respuesta, pub):
    trozos = {**pub("tottus-atun-1"), "codigo_barras": "7750243072304"}
    assert filas(respuesta("tottus_trozos_promo"), trozos, leer_tottus) == [
        (1, "unidad", D("6.50"), D("6.5000"), None), (2, "promo", D("10.40"), D("5.2000"), None)]


@pytest.mark.parametrize("texto, id_pub, motivo", [
    ("<html></html>", "tottus-arroz-1", "no muestra el producto"),
    ("tottus_trozos_promo", "tottus-atun-1", "código de barras distinto"),
    ("tottus_leche_6", "tottus-leche-1", "pack distinto"),
])
def test_tottus_rechaza_lo_que_no_es_el_producto(respuesta, pub, texto, id_pub, motivo):
    with pytest.raises(Rechazo, match=motivo):
        leer_tottus(texto if texto.startswith("<") else respuesta(texto), pub(id_pub))


@pytest.mark.parametrize("nombre, contenido, unidades", [
    ("Leche Evaporada Lata 390g Paquete 6un", "390g", 6),
    ("Sixpack Leche 390g", "390g", 6),
    ("Atún Pack 3 Und", "140g", 3),
    ("Pack Suavizante DOWNY Floral Botella 2600ml x2un", "2600ml", 2),
    ("Lavavajillas Líquido Ayudín 3x Poder Botella 900 mL", "900ml", 1),
    ("Twopack Avena Quaker Tradicional 900g", "900g", 2),
    ("Leche 390g", "390g", 1),
    ("Spaguetti Paquete 950 g", "950g", 1),  # 950 es el peso
    ("Nescafé Tradición Doypack 230g", "230g", 1),
    ("Papel Higiénico Doble Hoja 50 metros Paquete 12un", "12un", 1),  # el paquete de 12 rollos es la unidad
    ("Twelvepack Leche Reconstituida Gloria Lata 390g", "390g", 12),
    ("Trozos de Atún PRIMOR 6 Pack Lata 140g", "140g", 6),
    ("Sixpack Galletas Saladas Ritz Original 20g", "sixpack", 1),  # en galletas, el paquete de 6 es la unidad
    ("Pack 12 Galleta Oreo Rellena 432 g", "pack12", 1),
])
def test_unidades_en_el_nombre(nombre, contenido, unidades):
    assert unidades_en_nombre(nombre, contenido) == unidades


def test_compacto():
    assert compacto("Bolsa 5 Kg Costeño") == "bolsa5kgcosteno"
