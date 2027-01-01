"""Resume qué respondió cada tienda y guarda una muestra de Tottus para escribir su lector."""
import gzip
import json
import re
from pathlib import Path

archivo = sorted(Path("datos/bronze").glob("*.jsonl.gz"))[-1]
with gzip.open(archivo, "rt", encoding="utf-8") as f:
    respuestas = [json.loads(linea) for linea in f]

salida = {"archivo": archivo.name, "respuestas": [], "tottus": {}}
for r in respuestas:
    texto = r["respuesta"]
    salida["respuestas"].append([r["publicacion_id"], r["estado_http"], len(texto)])
    if r["tienda"] != "Tottus":
        if r["estado_http"] not in (200, 206):
            salida["respuestas"][-1].append(texto[:400])
        continue
    datos = {"largo": len(texto), "titulo": (re.findall(r"<title[^>]*>(.*?)</title>", texto, re.S) or [""])[0][:200]}
    bloque = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', texto, re.S)
    if bloque:
        pagina = json.loads(bloque.group(1)).get("props", {}).get("pageProps", {})
        datos["claves"] = {k: f"{type(v).__name__} {len(v) if hasattr(v, '__len__') else v}" for k, v in pagina.items()}
        datos["resultados"] = (pagina.get("results") or [])[:8]
    else:
        datos["inicio"] = texto[:800]
        datos["scripts"] = re.findall(r"<script[^>]{0,200}>", texto)[:30]
    datos["alrededor"] = [texto[max(0, m.start() - 300):m.start() + 900]
                          for m in list(re.finditer(r'internetPrice|data-internet-price|"prices"', texto))[:3]]
    salida["tottus"][r["publicacion_id"]] = datos
Path("muestra.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(salida["respuestas"], ensure_ascii=False))
