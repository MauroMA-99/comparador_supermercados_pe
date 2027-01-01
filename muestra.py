"""Anota la dirección pública de cada producto, para citar la fuente en el README."""
import gzip
import json
from pathlib import Path

archivo = sorted(Path("datos/bronze").glob("*.jsonl.gz"))[-1]
paginas = {}
with gzip.open(archivo, "rt", encoding="utf-8") as f:
    for r in map(json.loads, f):
        try:
            p = json.loads(r["respuesta"])[0]
            paginas[r["publicacion_id"]] = [r["estado_http"], p.get("link"), p.get("linkText"), p["productName"]]
        except (ValueError, IndexError, KeyError, TypeError):
            paginas[r["publicacion_id"]] = [r["estado_http"], r["url"], None, len(r["respuesta"])]
Path("muestra.json").write_text(json.dumps(paginas, ensure_ascii=False, indent=1), encoding="utf-8")
