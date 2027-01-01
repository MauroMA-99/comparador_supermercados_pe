"""Guarda una muestra de las páginas de producto de Tottus para escribir su lector."""
import json
import re
import time
from pathlib import Path

from canasta.bronze import PAUSA, descargar

BASE = "https://www.tottus.com.pe/tottus-pe/articulo/"
PAGINAS = {
    "arroz": "113707306/arroz-extra-costeno-bolsa-5-kg", "aceite": "119580635", "fideos": "115807056",
    "leche-1": "129087939", "leche-6": "129087930", "atun": "116902429", "promo-2x": "115878270",
}


def recortar(v, nivel=0):
    if isinstance(v, str):
        return v if len(v) <= 250 else v[:250] + f"... ({len(v)})"
    if isinstance(v, list):
        return [recortar(x, nivel + 1) for x in v[:6]] + ([f"... ({len(v)})"] if len(v) > 6 else [])
    if isinstance(v, dict):
        return {k: recortar(x, nivel + 1) for k, x in v.items()}
    return v


salida = {}
for nombre, ruta in PAGINAS.items():
    estado, texto = descargar(BASE + ruta)
    datos = {"ruta": ruta, "estado": estado, "largo": len(texto)}
    bloque = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', texto, re.S)
    if bloque:
        pagina = json.loads(bloque.group(1)).get("props", {}).get("pageProps", {})
        datos["claves"] = {k: type(v).__name__ for k, v in pagina.items()}
        datos["producto"] = recortar(pagina.get("productData"))
    else:
        datos["inicio"] = texto[:600]
    salida[nombre] = datos
    print(nombre, estado, len(texto), bool(bloque), flush=True)
    time.sleep(PAUSA)
Path("muestra.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
