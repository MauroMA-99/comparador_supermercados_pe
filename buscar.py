"""Anota qué producto y qué código de barras mostró cada página."""
import gzip
import json
import re
from pathlib import Path

archivo = sorted(Path("datos/bronze").glob("*.jsonl.gz"))[-1]
with gzip.open(archivo, "rt", encoding="utf-8") as f:
    for r in map(json.loads, f):
        try:
            if r["tienda"] == "Tottus":
                p = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r["respuesta"], re.S).group(1))["props"]["pageProps"]["productData"]
                v = p["variants"][0]
                print(r["publicacion_id"], "|", v.get("okayToShopBarcodes"), "|", p["name"], "|", [[x["type"], x["price"][0]] for x in v["prices"]], "|", [b["label"] for b in v.get("multipurposeBadges") or []])
            else:
                p = json.loads(r["respuesta"])[0]
                print(r["publicacion_id"], "|", p["items"][0].get("ean"), "|", p["productName"])
        except Exception as error:
            print(r["publicacion_id"], "| ERROR", type(error).__name__, r["estado_http"], r["respuesta"][:100])
