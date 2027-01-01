"""Busca productos candidatos en las cinco tiendas y guarda nombre, código, precio y promociones."""
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

from canasta.bronze import PAUSA, descargar

BUSQUEDAS = ["inca kola 3l", "coca cola 3l", "mayonesa alacena", "nescafe tradicion", "mantequilla gloria",
             "detergente bolivar", "detergente ariel", "papel higienico suave", "papel higienico elite",
             "yogurt gloria fresa", "avena quaker", "harina blanca flor", "lejia clorox", "colgate triple accion",
             "agua san luis", "galletas oreo", "milo"]
VTEX = {"Makro": "www.makro.plazavea.com.pe", "Plaza Vea": "www.plazavea.com.pe", "Metro": "www.metro.pe", "Wong": "www.wong.pe"}


def de_vtex(texto):
    filas = []
    for p in json.loads(texto):
        for item in p["items"][:1]:
            for v in item["sellers"]:
                if v["sellerId"] == "1":
                    o = v["commertialOffer"]
                    promos = [[t.get("Name"), {e["Name"]: e["Value"] for e in t["Effects"]["Parameters"]},
                               any(c["Name"] == "RestrictionsBins" for c in t["Conditions"]["Parameters"])]
                              for t in o.get("PromotionTeasers") or []]
                    filas.append({"nombre": p["productName"], "ean": item.get("ean"), "precio": o["Price"], "regular": o["ListPrice"],
                                  "stock": o["IsAvailable"], "pagina": p.get("link"), "foto": item["images"][0]["imageUrl"] if item.get("images") else None,
                                  "bi": p.get("CantidadBiPrecioMK"), "promos": promos})
    return filas


def de_tottus(texto):
    bloque = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', texto, re.S)
    filas = []
    for r in (json.loads(bloque.group(1))["props"]["pageProps"].get("results") or [])[:20] if bloque else []:
        filas.append({"nombre": r["displayName"], "id": r["productId"], "precio": [[p["type"], p["price"][0], p["crossed"]] for p in r["prices"]],
                      "pagina": r["url"], "foto": (r.get("mediaUrls") or [None])[0], "vende": r.get("sellerId"),
                      "promos": [b["label"] for b in r.get("multipurposeBadges") or []]})
    return filas


salida = {}
for texto in BUSQUEDAS:
    salida[texto] = {}
    for tienda, web in VTEX.items():
        estado, r = descargar(f"https://{web}/api/catalog_system/pub/products/search/{quote(texto)}?_from=0&_to=19")
        salida[texto][tienda] = de_vtex(r) if estado in (200, 206) else f"estado {estado}"
    estado, r = descargar(f"https://www.tottus.com.pe/tottus-pe/buscar?Ntt={quote(texto)}")
    salida[texto]["Tottus"] = de_tottus(r) if estado == 200 else f"estado {estado}"
    print(texto, {t: len(v) if isinstance(v, list) else v for t, v in salida[texto].items()}, flush=True)
    time.sleep(PAUSA)  # una ronda por las cinco tiendas y se espera
Path("encontrados.json").write_text(json.dumps(salida, ensure_ascii=False, indent=0), encoding="utf-8")
