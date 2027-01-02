"""Corridas completas con tiendas simuladas. Los precios del segundo día son inventados y solo viven aquí."""
import csv
import gzip
import json
from datetime import date, datetime
from decimal import Decimal as D

import correr

CONFIG = correr.RAIZ / "pruebas/config"
PAGINAS = len(correr.leer_csv(CONFIG / "publicaciones.csv"))
COSTOS = sum(len(c["cantidades"].split()) for c in correr.leer_csv(CONFIG / "productos.csv")) * 5


def tiendas(respuestas, caidas=False):
    """Simula la web: en las páginas no indicadas el producto no aparece, o la tienda está caída."""
    visitas = []

    def descargar(url):
        visitas.append(url)
        return (0, "ConnectionError: sin conexión") if caidas else (200, respuestas.get(url, "[]"))
    descargar.visitas = visitas
    return descargar


def fideos(respuesta, precio):
    datos = json.loads(respuesta("metro_fideos_1"))
    datos[0]["items"][0]["sellers"][0]["commertialOffer"]["Price"] = precio
    return json.dumps(datos)


def corre(copia, dia, respuestas):
    return correr.correr(copia, ahora=datetime(2027, 1, dia, 8), descargar=tiendas(respuestas), pausa=0)


def test_dia_1_sin_red(copia):
    motor, _, _ = correr.correr(copia, sin_red=True)
    assert motor.consultar("SELECT COUNT(*) n FROM canasta_gold.costo_por_cantidad")[0]["n"] == COSTOS
    canastas = {(c["grupo"], c["tienda"]): (c["costo"], c["pct_mas_caro"]) for c in motor.consultar("SELECT * FROM canasta_gold.canasta_diaria")}
    assert {t: canastas["Canasta básica", t][0] for t in ("Makro", "Tottus", "Plaza Vea", "Metro", "Wong")} == {
        "Makro": D("107.20"), "Tottus": D("107.30"), "Plaza Vea": D("108.80"), "Metro": D("111.30"), "Wong": None}
    # Enlatados: 6 leches y 6 atunes. 22.90 + 33.00 en Makro; en Wong no está esa leche. 60.00 / 55.90 = 1.0733
    assert canastas["Enlatados", "Makro"] == (D("55.90"), D("0.0")) and canastas["Enlatados", "Metro"] == (D("60.00"), D("7.3"))
    assert canastas["Enlatados", "Wong"] == (None, None)
    packs = motor.consultar("SELECT * FROM canasta_gold.packs ORDER BY ahorro")
    assert len(packs) == 9 and (packs[0]["tienda"], packs[0]["unidades"], packs[0]["ahorro"], packs[0]["conviene"]) == ("Metro", 4, D("-0.40"), False)


def test_historial_mide_el_cambio_entre_dias(copia, respuesta, pub):
    url = pub("metro-fideos-1")["url"]
    motor, precios, rechazados = corre(copia, 2, {url: fideos(respuesta, 5.72)})
    assert len(precios) == 1 and len(rechazados) == PAGINAS - 1
    filas = motor.consultar("""SELECT fecha, precio_total, cambio_pct FROM canasta_gold.historial_precios
                               WHERE tienda = 'Metro' AND producto LIKE 'Fideos%' AND cantidad = 1 ORDER BY fecha""")
    assert [(f["fecha"], f["precio_total"]) for f in filas] == [(date(2027, 1, 1), D("5.20")), (date(2027, 1, 2), D("5.72"))]
    assert filas[0]["cambio_pct"] is None and float(filas[1]["cambio_pct"]) == 10.0  # 5.72 / 5.20 - 1


def test_dos_cargas_el_mismo_dia_no_duplican(copia, respuesta, pub):
    url = pub("metro-fideos-1")["url"]
    corre(copia, 2, {url: fideos(respuesta, 5.5)})
    motor, _, _ = corre(copia, 2, {url: fideos(respuesta, 5.3)})
    assert [f["precio_total"] for f in motor.consultar("SELECT precio_total FROM canasta_silver.precios WHERE fecha = DATE '2027-01-02'")] == [D("5.30")]
    with open(copia / "datos/precios/2027-01-02.csv", encoding="utf-8") as f:
        assert [r["precio_total"] for r in csv.DictReader(f)] == ["5.30"]


def test_el_intento_de_respaldo_lee_solo_lo_que_falta(copia, respuesta, pub):
    metro, makro = pub("metro-fideos-1")["url"], pub("makro-atun-6")["url"]
    corre(copia, 2, {metro: respuesta("metro_fideos_1")})  # en el primer intento solo respondió una página
    web = tiendas({metro: fideos(respuesta, 9.9), makro: respuesta("makro_atun_6")})
    correr.correr(copia, pendiente=True, ahora=datetime(2027, 1, 2, 9), descargar=web, pausa=0)
    assert metro not in web.visitas and len(web.visitas) == PAGINAS - 1
    with open(copia / "datos/precios/2027-01-02.csv", encoding="utf-8") as f:
        cargas = {(r["publicacion_id"], r["carga_id"][-6:]) for r in csv.DictReader(f)}
    assert cargas == {("metro-fideos-1", "080000"), ("makro-atun-6", "090000")}


def test_si_el_dia_ya_esta_completo_no_abre_ninguna_pagina(copia):
    antes, web = (copia / "datos/precios/2027-01-01.csv").read_bytes(), tiendas({})
    _, precios, rechazados = correr.correr(copia, pendiente=True, ahora=datetime(2027, 1, 1, 9), descargar=web, pausa=0)
    assert web.visitas == precios == rechazados == []
    assert (copia / "datos/precios/2027-01-01.csv").read_bytes() == antes and not (copia / "datos/bronze").exists()


def test_si_un_precio_por_cantidad_desaparece_no_queda_el_anterior(copia, respuesta, pub):
    url = pub("makro-atun-6")["url"]
    corre(copia, 2, {url: respuesta("makro_atun_6")})
    sin_promo = json.loads(respuesta("makro_atun_6"))
    sin_promo[0]["items"][0]["sellers"][0]["commertialOffer"]["PromotionTeasers"] = []
    motor, _, _ = corre(copia, 2, {url: json.dumps(sin_promo)})
    assert [f["tipo"] for f in motor.consultar("SELECT tipo FROM canasta_silver.precios WHERE fecha = DATE '2027-01-02'")] == ["pack"]


def test_una_pagina_a_medias_se_lee_otra_vez_y_no_detiene_la_carga(copia, respuesta, pub):
    fideos_tottus, fideos_metro = pub("tottus-fideos-1")["url"], pub("metro-fideos-1")["url"]
    buena = respuesta("tottus_fideos_1")
    a_medias = buena.replace('"primaryVariantId": "115807059"', '"primaryVariantId": "0"')
    assert a_medias != buena
    for segunda, precios_tottus, motivos in ((buena, [D("4.80")], []), (a_medias, [], ["sin el detalle del producto"])):
        llegan = iter([a_medias, segunda])

        def web(url):
            return 200, next(llegan) if url == fideos_tottus else respuesta("metro_fideos_1") if url == fideos_metro else "[]"
        motor, precios, rechazados = correr.correr(copia, ahora=datetime(2027, 1, 2, 8), descargar=web, pausa=0)
        assert [p["precio_total"] for p in precios if p["tienda"] == "Tottus"] == precios_tottus
        assert [p["precio_total"] for p in precios if p["tienda"] == "Metro"] == [D("5.20")]
        raros = [r["motivo"] for r in rechazados if r["publicacion_id"] == "tottus-fideos-1"]
        assert len(raros) == len(motivos) and all(m in r for m, r in zip(motivos, raros))
        with gzip.open(copia / "datos/bronze/20270102-080000.jsonl.gz", "rt", encoding="utf-8") as f:
            guardadas = [json.loads(linea) for linea in f]
        assert len(guardadas) == PAGINAS  # una respuesta por página: la última
        assert [r["respuesta"] for r in guardadas if r["publicacion_id"] == "tottus-fideos-1"] == [segunda]


def test_tienda_caida_no_borra_ni_insiste(copia):
    web = tiendas({}, caidas=True)
    motor, precios, rechazados = correr.correr(copia, ahora=datetime(2027, 1, 2, 8), descargar=web, pausa=0)
    assert precios == [] and len(rechazados) == PAGINAS
    assert len(web.visitas) == 10  # dos intentos por tienda y se detiene
    assert not (copia / "datos/precios/2027-01-02.csv").exists()
    assert motor.consultar("SELECT COUNT(*) n FROM canasta_silver.precios")[0]["n"] == 37
    assert "1 de enero de 2027" in (copia / "README.md").read_text(encoding="utf-8")
