"""Bronze: lee cada página y guarda la respuesta completa, sin tocarla."""
import time
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

LIMA = ZoneInfo("America/Lima")
CABECERAS = {"User-Agent": "comparador_supermercados_pe/1.0 (proyecto personal de comparacion de precios)",
             "Accept-Language": "es-PE,es;q=0.9"}
PAUSA = 1.5  # segundos entre páginas, para no cargar a las tiendas
FALLAS_MAXIMAS = 2  # después de estas fallas seguidas se deja tranquila a la tienda


def descargar(url, intentos=3):
    """Devuelve (estado_http, texto). Estado 0: la tienda no respondió."""
    estado, texto = 0, ""
    for n in range(intentos):
        if n:
            time.sleep(2 ** n)
        try:
            r = requests.get(url, headers=CABECERAS, timeout=30)
            estado, texto = r.status_code, r.text
            if estado != 429 and estado < 500:
                break
        except requests.RequestException as error:
            estado, texto = 0, f"{type(error).__name__}: {error}"
            if isinstance(error, requests.exceptions.ProxyError):
                break  # la red no permite esa web: insistir no sirve
    return estado, texto


def cargar(motor, publicaciones, carga_id, descargar=descargar, pausa=PAUSA):
    """Lee cada página una vez y agrega a bronze una fila por publicación."""
    fallas, filas = Counter(), []
    for p in publicaciones:
        tienda = p["tienda"]
        if fallas[tienda] >= FALLAS_MAXIMAS:
            estado, texto = 0, "omitida: la tienda no está respondiendo"
        else:
            if filas:
                time.sleep(pausa)
            estado, texto = descargar(p["url"])
        fallas[tienda] = 0 if estado in (200, 206) else fallas[tienda] + 1
        filas.append({"carga_id": carga_id, "capturado_en": datetime.now(LIMA).replace(tzinfo=None, microsecond=0),
                      "tienda": tienda, "publicacion_id": p["publicacion_id"], "url": p["url"],
                      "estado_http": estado, "respuesta": texto})
    motor.agregar("canasta_bronze.respuestas", filas)
    return filas
