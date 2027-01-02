"""Corre una carga completa: bronze -> silver -> gold -> README.md

    python correr.py              lee las tiendas y actualiza todo
    python correr.py --pendiente  lee solo las páginas que aún no tienen precio de hoy
    python correr.py --sin-red    rehace gold y el README con los precios ya guardados

El historial vive en datos/precios, un archivo por día. Con esos archivos se
reconstruyen todas las tablas, así que no hace falta guardar la base.
"""
import csv
import gzip
import json
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from canasta import bronze, gold, readme, silver
from canasta.motor import Motor

RAIZ = Path(__file__).parent


def leer_csv(ruta):
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def precio_desde_csv(f):
    decimal = lambda v: Decimal(v) if v else None
    return {**f, "fecha": date.fromisoformat(f["fecha"]), "cantidad": int(f["cantidad"]),
            "disponible": f["disponible"] == "true",
            **{c: decimal(f[c]) for c in ("precio_total", "precio_unidad", "precio_regular", "precio_tarjeta")}}


def leer_configuracion(raiz):
    """Los archivos de config. Devuelve (publicaciones, {nombre: datos del producto})."""
    productos = leer_csv(raiz / "config/productos.csv")
    return leer_csv(raiz / "config/publicaciones.csv"), {
        p["producto"]: {**p, "cantidades": [int(n) for n in p["cantidades"].split()]} for p in productos}


def preparar(motor, raiz):
    """Crea las tablas que falten y guarda en ellas la configuración. También la devuelve."""
    motor.guion(raiz / "sql/tablas.sql")
    publicaciones, productos = leer_configuracion(raiz)
    motor.reemplazar("canasta_silver.publicaciones",
                     [{**p, "unidades_por_pack": int(p["unidades_por_pack"])} for p in publicaciones])
    canastas = [("Canasta básica", p["producto"], p["cantidad_canasta"]) for p in productos.values() if p["cantidad_canasta"]]
    canastas += [(p["grupo"], p["producto"], p["cantidad_grupo"]) for p in productos.values() if p["grupo"]]
    motor.reemplazar("canasta_silver.canastas", [{"grupo": g, "producto": p, "cantidad": int(n)} for g, p, n in canastas])
    return publicaciones, productos


def ultimas_cargas(motor):
    """{fecha: última carga que ya está en el historial}."""
    return {f["fecha"]: f["carga_id"] for f in motor.consultar(
        "SELECT fecha, MAX(carga_id) AS carga_id FROM canasta_silver.precios GROUP BY fecha")}


def cargar_historial(motor, raiz):
    """Pasa al historial los días de datos/precios que falten o que tengan una carga más nueva. Devuelve esas fechas."""
    ultimas, fechas = ultimas_cargas(motor), []
    for ruta in sorted((raiz / "datos/precios").glob("*.csv")):
        filas = [precio_desde_csv(f) for f in leer_csv(ruta)]
        if max(f["carga_id"] for f in filas) > ultimas.get(filas[0]["fecha"], ""):
            motor.reemplazar("canasta_silver.precios", filas, ("fecha",))
            fechas.append(filas[0]["fecha"])
    return fechas


def con_precio(motor, fecha):
    """Las páginas que ya tienen precio ese día."""
    return {f["publicacion_id"] for f in motor.consultar(
        f"SELECT DISTINCT publicacion_id FROM canasta_silver.precios WHERE fecha = DATE '{fecha}'")}


def leer(publicaciones, carga_id, fecha, **opciones):
    """Lee las páginas de las tiendas. Si alguna llega a medias, la lee una vez más."""
    respuestas = bronze.leer(publicaciones, carga_id, **opciones)
    _, rechazados = silver.interpretar(respuestas, publicaciones, fecha)
    a_medias = {r["publicacion_id"] for r in rechazados if r["motivo"].startswith(silver.INESPERADA)}
    if not a_medias:
        return respuestas
    otra = bronze.leer([p for p in publicaciones if p["publicacion_id"] in a_medias], carga_id, **opciones)
    return [r for r in respuestas if r["publicacion_id"] not in a_medias] + otra


def guardar_respuestas(carpeta, carga_id, respuestas):
    """Un archivo por carga, con una respuesta por línea."""
    ruta = Path(carpeta) / f"{carga_id}.jsonl.gz"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(ruta, "wt", encoding="utf-8") as f:
        for r in respuestas:
            f.write(json.dumps({**r, "capturado_en": r["capturado_en"].isoformat()}, ensure_ascii=False) + "\n")


def guardar_precios(motor, raiz, fecha):
    filas = motor.consultar(f"""SELECT * FROM canasta_silver.precios WHERE fecha = DATE '{fecha}'
                                ORDER BY tienda, publicacion_id, cantidad""")
    with open(raiz / f"datos/precios/{fecha}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, filas[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows({**r, "disponible": str(r["disponible"]).lower()} for r in filas)


def correr(raiz=RAIZ, sin_red=False, pendiente=False, ahora=None, **opciones):
    """Devuelve (motor, precios, rechazados). opciones: descargar y pausa, para las pruebas."""
    motor = Motor()
    publicaciones, productos = preparar(motor, raiz)
    cargar_historial(motor, raiz)
    precios, rechazados = [], []
    ahora = ahora or datetime.now(bronze.LIMA)
    carga_id, fecha = ahora.strftime("%Y%m%d-%H%M%S"), ahora.date()
    listas = con_precio(motor, fecha) if pendiente else set()
    por_leer = [] if sin_red else [p for p in publicaciones if p["publicacion_id"] not in listas]
    if por_leer:
        respuestas = leer(por_leer, carga_id, fecha, **opciones)
        guardar_respuestas(raiz / "datos/bronze", carga_id, respuestas)
        motor.agregar("canasta_bronze.respuestas", respuestas)
        precios, rechazados = silver.cargar(motor, respuestas, publicaciones, fecha)
        if precios:
            guardar_precios(motor, raiz, fecha)
    for f in motor.consultar("SELECT DISTINCT fecha FROM canasta_silver.precios ORDER BY fecha"):
        gold.cargar(motor, f["fecha"], productos, list(readme.TIENDAS))
    motor.guion(raiz / "sql/gold.sql")
    readme.escribir(motor, raiz / "README.md", productos)
    return motor, precios, rechazados


if __name__ == "__main__":
    sin_red, pendiente = "--sin-red" in sys.argv, "--pendiente" in sys.argv
    motor, precios, rechazados = correr(sin_red=sin_red, pendiente=pendiente)
    if pendiente and not precios and not rechazados:
        print("Los precios de hoy ya están completos: no hay nada que leer.")
    elif not sin_red:
        print(f"{len({p['publicacion_id'] for p in precios})} páginas con precio, {len(rechazados)} con problema")
        for r in rechazados:
            print(f"  {r['publicacion_id']}: {r['motivo']}")
        if not precios and not (pendiente and con_precio(motor, rechazados[0]["fecha"])):
            sys.exit("Ninguna página dio precio. El historial queda como estaba.")
    dias = motor.consultar("SELECT COUNT(DISTINCT fecha) AS dias, COUNT(*) AS filas FROM canasta_silver.precios")[0]
    print(f"historial: {dias['filas']} precios en {dias['dias']} día(s)")
    grupo = None
    for c in motor.consultar("""SELECT * FROM canasta_gold.canasta_diaria
                                WHERE fecha = (SELECT MAX(fecha) FROM canasta_gold.canasta_diaria) ORDER BY grupo, costo"""):
        if c["grupo"] != grupo:
            grupo = c["grupo"]
            print(grupo)
        print(f"  {c['tienda']:<10}", f"S/ {c['costo']:>6}  {c['pct_mas_caro']:+.1f} % sobre el más barato" if c["completa"] else "le falta algún producto")
