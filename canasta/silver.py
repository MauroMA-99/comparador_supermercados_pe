"""Silver: convierte cada respuesta en precios limpios, o en un rechazo con su motivo."""
import json
import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal

PALABRAS_PACK = {"twopack": 2, "tripack": 3, "fourpack": 4, "sixpack": 6, "twelvepack": 12}
INESPERADA = "respuesta inesperada"  # así empieza el motivo cuando la página llegó a medias o cambió de formato


class Rechazo(Exception):
    """La respuesta no sirve. El texto dice por qué."""


def dinero(valor):
    return Decimal(str(valor)).quantize(Decimal("0.01"), ROUND_HALF_UP)


def compacto(texto):
    """Minúsculas, sin tildes ni espacios: 'Bolsa 5 Kg' -> 'bolsa5kg'."""
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sin_tildes if not unicodedata.combining(c) and not c.isspace())


def unidades_en_nombre(nombre, contenido):
    """Cuántas unidades trae. Primero quita el contenido: 'Paquete 950 g' es una bolsa, no 950."""
    texto = re.sub(rf"(?<![\d.]){re.escape(compacto(contenido))}", " ", compacto(nombre))
    for palabra, n in PALABRAS_PACK.items():
        if palabra in texto:
            return n
    pack = re.search(r"(?:paquete|pack)x?(\d+)|x(\d+)un|(\d+)pack", texto)  # "Paquete 6un", "Pack … x2un", "6 Pack"
    return int(next(filter(None, pack.groups()))) if pack else 1


def validar(nombre, codigo, pub):
    """El nombre y el código de barras deben ser los del producto que buscamos."""
    if not re.search(rf"(?<![\d.]){re.escape(compacto(pub['contenido']))}", compacto(nombre)):
        raise Rechazo(f"peso distinto: se esperaba {pub['contenido']} y dice '{nombre}'")
    n = unidades_en_nombre(nombre, pub["contenido"])
    if n != int(pub["unidades_por_pack"]):
        raise Rechazo(f"pack distinto: se esperaban {pub['unidades_por_pack']} unidades y son {n}")
    if pub["codigo_barras"] and codigo and codigo != pub["codigo_barras"]:
        raise Rechazo(f"código de barras distinto: se esperaba {pub['codigo_barras']} y es {codigo}")


def leer_promociones(producto, oferta, precio):
    """Devuelve (precio_con_tarjeta, [(packs, precio_por_pack, tipo)]).

    escalon: desde N packs, todos bajan de precio. promo: N packs por un precio fijo.
    """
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
            escalones.append((packs, Decimal(lleva.group(2)) / packs, "promo"))
        elif con_descuento is None:
            continue
        elif "RestrictionsBins" in condiciones:  # solo pagando con ciertas tarjetas
            tarjetas.append(dinero(con_descuento))
        elif nombre.startswith("MAKRO-Bi-Precio") and producto.get("CantidadBiPrecioMK"):
            escalones.append((int(producto["CantidadBiPrecioMK"][0]), con_descuento, "escalon"))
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
    variante = next((v for v in producto["variants"] if v["id"] == producto["primaryVariantId"]), None)
    if not variante:
        raise ValueError("la página llegó sin el detalle del producto")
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
            escalones.append((packs, Decimal(lleva.group(2)) / packs, "promo"))
    return {"precio": precio, "regular": max(tachados, default=precio), "tarjeta": tarjeta,
            "disponible": variante["isPurchaseable"] and variante["isOnlineSellable"], "escalones": escalones}


def filas_de_precio(lectura, pub, fecha, carga_id):
    """Una fila por el precio normal y una más por cada precio por cantidad."""
    por_pack = int(pub["unidades_por_pack"])
    casos = [(1, lectura["precio"], "unidad" if por_pack == 1 else "pack", lectura["regular"], lectura["tarjeta"])]
    casos += [(packs, precio, tipo, None, None) for packs, precio, tipo in lectura["escalones"]]
    filas = []
    for packs, precio, tipo, regular, tarjeta in casos:
        cantidad, total = packs * por_pack, dinero(precio * packs)
        filas.append({"fecha": fecha, "carga_id": carga_id, "publicacion_id": pub["publicacion_id"],
                      "tienda": pub["tienda"], "producto": pub["producto"], "cantidad": cantidad, "tipo": tipo,
                      "precio_total": total, "precio_unidad": (total / cantidad).quantize(Decimal("0.0001")),
                      "precio_regular": regular, "precio_tarjeta": tarjeta, "disponible": lectura["disponible"]})
    return filas


def interpretar(respuestas, publicaciones, fecha):
    """Convierte las respuestas en (precios, rechazados), sin guardar nada."""
    por_id = {p["publicacion_id"]: p for p in publicaciones}
    precios, rechazados = [], []
    for r in respuestas:
        pub = por_id.get(r["publicacion_id"])
        if not pub:
            continue  # una página que ya no se vigila
        try:
            if r["estado_http"] not in (200, 206):
                raise Rechazo(f"la página no cargó (estado {r['estado_http']}): {r['respuesta'][:120]}")
            leer = leer_tottus if pub["tienda"] == "Tottus" else leer_vtex
            precios += filas_de_precio(leer(r["respuesta"], pub), pub, fecha, r["carga_id"])
        except Exception as error:  # una página con problema no detiene a las demás: queda en rechazados
            motivo = str(error) if isinstance(error, Rechazo) else f"{INESPERADA} ({type(error).__name__}: {error})"
            rechazados.append({"fecha": fecha, "carga_id": r["carga_id"], "publicacion_id": pub["publicacion_id"],
                               "tienda": pub["tienda"], "producto": pub["producto"], "motivo": motivo})
    return precios, rechazados


def cargar(motor, respuestas, publicaciones, fecha):
    """Guarda los precios y los rechazos de una carga. Si se repite el mismo día, reemplaza en vez de duplicar."""
    precios, rechazados = interpretar(respuestas, publicaciones, fecha)
    motor.reemplazar("canasta_silver.precios", precios, ("fecha", "publicacion_id"))
    leidas = ", ".join(f"'{r['publicacion_id']}'" for r in respuestas)
    if leidas:
        motor.ejecutar(f"DELETE FROM canasta_silver.rechazados WHERE fecha = DATE '{fecha}' AND publicacion_id IN ({leidas})")
    motor.agregar("canasta_silver.rechazados", rechazados)
    return precios, rechazados
