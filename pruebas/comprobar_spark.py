"""Corre sql/tablas.sql y sql/gold.sql en Spark y compara con DuckDB.

Sirve para saber que las consultas pasarán a Databricks sin cambios. No es parte
de pytest porque Spark pesa mucho: python pruebas/comprobar_spark.py
"""
import shutil
import sys
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path

from pyspark.sql import SparkSession

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))
import correr  # noqa: E402
from canasta import gold, readme  # noqa: E402
from canasta.motor import sentencias  # noqa: E402

copia = Path(tempfile.mkdtemp()) / "copia"
for carpeta in ("config", "sql"):
    shutil.copytree(RAIZ / carpeta, copia / carpeta)
shutil.copytree(RAIZ / "pruebas/datos", copia / "datos/precios")
motor, _, _ = correr.correr(copia, sin_red=True)
# Segundo día inventado (5 % más caro) solo para comparar los cambios entre fechas.
dia_2 = [{**f, "fecha": date(2027, 1, 2), "precio_total": round(f["precio_total"] * Decimal("1.05"), 2),
          "precio_unidad": round(f["precio_unidad"] * Decimal("1.05"), 4)} for f in motor.consultar("SELECT * FROM canasta_silver.precios")]
motor.agregar("canasta_silver.precios", dia_2)
productos = {p["producto"]: {"cantidades": [int(n) for n in p["cantidades_cuadro"].split()]} for p in correr.leer_csv(RAIZ / "config/productos.csv")}
gold.cargar(motor, date(2027, 1, 2), productos, list(readme.TIENDAS))

almacen = tempfile.mkdtemp()
spark = (SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "2")
         .config("spark.sql.warehouse.dir", almacen).config("spark.sql.ansi.enabled", "true").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")


def guion(ruta):
    for sentencia in sentencias(ruta):
        spark.sql(sentencia)


guion(RAIZ / "sql/tablas.sql")
for tabla in ("canasta_silver.precios", "canasta_silver.canasta", "canasta_gold.costo_por_cantidad"):
    spark.createDataFrame(motor.consultar(f"SELECT * FROM {tabla}"), spark.table(tabla).schema).write.insertInto(tabla)
guion(RAIZ / "sql/gold.sql")


def igualar(filas):
    return sorted(tuple(str(float(v)) if isinstance(v, (Decimal, float)) else str(v) for v in f.values()) for f in filas)


TIPOS = {"VARCHAR": "string", "INTEGER": "int"}  # los demás se llaman igual en los dos
todo_bien = True
for vista in ("historial_precios", "packs", "canasta_diaria"):
    tipos = [(c["column_name"], TIPOS.get(c["column_type"], c["column_type"].lower())) for c in motor.consultar(f"DESCRIBE canasta_gold.{vista}")]
    if tipos != spark.table(f"canasta_gold.{vista}").dtypes:
        todo_bien = False
        print(f"{vista}: tipos distintos", tipos, spark.table(f"canasta_gold.{vista}").dtypes)
    en_duck = igualar(motor.consultar(f"SELECT * FROM canasta_gold.{vista}"))
    en_spark = igualar([r.asDict() for r in spark.table(f"canasta_gold.{vista}").collect()])
    todo_bien &= en_duck == en_spark
    print(f"{vista}: {len(en_spark)} filas, {'iguales' if en_duck == en_spark else 'DISTINTAS'}")
    if en_duck != en_spark:
        print([p for p in zip(en_duck, en_spark) if p[0] != p[1]][:3])
spark.stop()
sys.exit(0 if todo_bien else 1)
