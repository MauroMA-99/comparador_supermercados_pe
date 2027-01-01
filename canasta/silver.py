"""Silver: convierte cada respuesta en precios limpios, o en un rechazo con su motivo."""
import json
import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal

PALABRAS_PACK = {"twopack": 2, "tripack": 3, "fourpack": 4, "sixpack": 6}


class Rechazo(Exception):
    """La respuesta no sirve. El texto dice por qué."""


def dinero(valor):
    return Decimal(str(valor)).quantize(Decimal("0.01"), ROUND_HALF_UP)


def sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))


def compacto(texto):
    """Minúsculas, sin tildes ni espacios: 'Bolsa 5 Kg' -> 'bolsa5kg'."""
    return "".join(sin_tildes(texto).split())


def unidades_en_nombre(nombre):
    texto = compacto(nombre)
    for palabra, n in PALABRAS_PACK.items():
        if palabra in texto:
            return n
    # "Paquete 6un" son 6 unidades; "Paquete 950 g" es una sola.
    pack = re.search(r"(?:paquete|pack)\s*x?\s*(\d+)(?!\d|\.\d|\s*(?:kg|g|ml|l)\b)", sin_tildes(nombre))
    return int(pack.group(1)) if pack else 1


def validar(nombre, codigo, pub):
    """El nombre y el código de barras deben ser los del producto que buscamos."""
    contenido = compacto(pub["contenido"])
    if not re.search(rf"(?<![\d.]){re.escape(contenido)}", compacto(nombre)):
        raise Rechazo(f"peso distinto: se esperaba {pub['contenido']} y dice '{nombre}'")
    n = unidades_en_nombre(nombre)
    if n != int(pub["unidades_por_pack"]):
        raise Rechazo(f"pack distinto: se esperaban {pub['unidades_por_pack']} unidades y son {n}")
    if pub["codigo_barras"] and codigo and codigo != pub["codigo_barras"]:
        raise Rechazo(f"código de barras distinto: se esperaba {pub['codigo_barras']} y es {codigo}")


def leer_promociones(producto, oferta, precio):
    """Devuelve (precio_con_tarjeta, [(desde_packs, precio_por_pack)])."""
    tarjetas, escalones = [], []
    for promo in oferta.get("PromotionTeasers") or []:
        nombre = promo.get("Name", "")
        condiciones = {c["Name"]: c["Value"] for c in promo["Conditions"]["Parameters"]}
        efectos = {e["Name"]: e["Value"] for e in promo["Effects"]["Parameters"]}
        con_descuento = None
        if "PercentualDiscount" in efectos:
            con_descuento = precio * (100 - Decimal(efectos["PercentualDiscount"])) / 100
        elif "PromotionalPriceTableItemsDiscount" in efectos:
            con_descuento = precio - Decimal(efectos["PromotionalPriceTableItemsDiscount"])
        lleva = re.match(r"Tag-p(\d+)x(\d+(?:\.\d+)?)", nombre)  # "Tag-p2x9.90": 2 por 9.90
        if lleva:
            packs = int(lleva.group(1))
            escalones.append((packs, Decimal(lleva.group(2)) / packs))
        elif con_descuento is None:
            continue
        elif "RestrictionsBins" in condiciones:  # solo pagando con ciertas tarjetas
            tarjetas.append(dinero(con_descuento))
        elif nombre.startswith("MAKRO-Bi-Precio") and producto.get("CantidadBiPrecioMK"):
            escalones.append((int(producto["CantidadBiPrecioMK"][0]), con_descuento))
    return min(tarjetas, default=None), escalones


def leer_vtex(texto, pub):
    """Makro, Plaza Vea, Metro y Wong responden con el mismo formato (VTEX)."""
    productos = json.loads(texto)
    if not productos:
        raise Rechazo("la tienda no muestra el producto")
    producto, item = productos[0], productos[0]["items"][0]
    validar(producto["productName"], item.get("ean"), pub)
    propia = [v for v in item["sellers"] if v["sellerId"] == "1"]
    if not propia:
        raise Rechazo("no lo vende la propia tienda")
    oferta = propia[0]["commertialOffer"]
    precio = dinero(oferta["Price"])
    if precio <= 0:
        raise Rechazo("sin stock: la tienda no da precio")
    tarjeta, escalones = leer_promociones(producto, oferta, precio)
    return {"precio": precio, "regular": dinero(oferta["ListPrice"]), "tarjeta": tarjeta,
            "disponible": bool(oferta["IsAvailable"]), "escalones": escalones}


def leer_tottus(texto, pub):
    """Tottus entrega la página completa. Los datos del producto vienen adentro, en un bloque JSON."""
    bloque = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', texto, re.S)
    producto = json.loads(bloque.group(1))["props"]["pageProps"].get("productData") if bloque else None
    if not producto:
        raise Rechazo("la tienda no muestra el producto")
    variante = next(v for v in producto["variants"] if v["id"] == producto["primaryVariantId"])
    codigos = variante.get("okayToShopBarcodes") or [None]
    validar(producto["name"], pub["codigo_barras"] if pub["codigo_barras"] in codigos else codigos[0], pub)
    if producto["sellerInfo"]["sellerId"] != "TOTTUS_PERU":
        raise Rechazo("no lo vende la propia tienda")
    vigentes, tachados = {}, []
    for p in variante["prices"]:
        valor = dinero(p["price"][0].replace(",", ""))
        if p["crossed"]:
            tachados.append(valor)
        else:
            vigentes[p["type"]] = valor
    tarjeta = vigentes.pop("cmrPrice", None)  # solo pagando con la tarjeta del grupo
    if not vigentes:
        raise Rechazo("sin stock: la tienda no da precio")
    precio = min(vigentes.values())
    escalones = []
    for etiqueta in variante.get("multipurposeBadges") or []:
        lleva = re.search(r"(\d+)x S/ ?(\d+(?:\.\d+)?)", etiqueta.get("label", ""))  # "Agregar 2x S/10.4": 2 por 10.40
        if lleva:
            packs = int(lleva.group(1))
            escalones.append((packs, Decimal(lleva.group(2)) / packs))
    return {"precio": precio, "regular": max(tachados, default=precio), "tarjeta": tarjeta,
            "disponible": variante["isPurchaseable"] and variante["isOnlineSellable"], "escalones": escalones}


def filas_de_precio(lectura, pub, fecha, carga_id):
    """Una fila por el precio normal y una más por cada precio por cantidad."""
    por_pack = int(pub["unidades_por_pack"])
    casos = [(1, lectura["precio"], "unidad" if por_pack == 1 else "pack", lectura["regular"], lectura["tarjeta"])]
    casos += [(packs, precio, "escalon", None, None) for packs, precio in lectura["escalones"]]
    filas = []
    for packs, precio, tipo, regular, tarjeta in casos:
        cantidad, total = packs * por_pack, dinero(precio * packs)
        filas.append({"fecha": fecha, "carga_id": carga_id, "publicacion_id": pub["publicacion_id"],
                      "tienda": pub["tienda"], "producto": pub["producto"], "cantidad": cantidad, "tipo": tipo,
                      "precio_total": total, "precio_unidad": (total / cantidad).quantize(Decimal("0.0001")),
                      "precio_regular": regular, "precio_tarjeta": tarjeta, "disponible": lectura["disponible"]})
    return filas


def cargar(motor, respuestas, publicaciones, fecha):
    """Interpreta las respuestas de una carga. Si se repite el mismo día, reemplaza en vez de duplicar."""
    por_id = {p["publicacion_id"]: p for p in publicaciones}
    precios, rechazados = [], []
    for r in respuestas:
        pub = por_id[r["publicacion_id"]]
        try:
            if r["estado_http"] not in (200, 206):
                raise Rechazo(f"la página no cargó (estado {r['estado_http']}): {r['respuesta'][:120]}")
            leer = leer_tottus if pub["tienda"] == "Tottus" else leer_vtex
            precios += filas_de_precio(leer(r["respuesta"], pub), pub, fecha, r["carga_id"])
        except (Rechazo, ValueError, KeyError, IndexError, TypeError) as error:
            motivo = str(error) if isinstance(error, Rechazo) else f"respuesta inesperada ({type(error).__name__}: {error})"
            rechazados.append({"fecha": fecha, "carga_id": r["carga_id"], "publicacion_id": pub["publicacion_id"],
                               "tienda": pub["tienda"], "producto": pub["producto"], "motivo": motivo})
    motor.reemplazar("canasta_silver.precios", precios, ("fecha", "publicacion_id"))
    leidas = ", ".join(f"'{r['publicacion_id']}'" for r in respuestas)
    if leidas:
        motor.ejecutar(f"DELETE FROM canasta_silver.rechazados WHERE fecha = DATE '{fecha}' AND publicacion_id IN ({leidas})")
    motor.agregar("canasta_silver.rechazados", rechazados)
    return precios, rechazados
