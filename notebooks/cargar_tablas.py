# Databricks notebook source
# MAGIC %md
# MAGIC # Comparador de precios: bronze, silver y gold
# MAGIC
# MAGIC GitHub Actions lee las tiendas cada madrugada. Este notebook pasa esos datos a tablas de Databricks, con el mismo código del repositorio.
# MAGIC
# MAGIC Si se corre dos veces, no duplica nada. Qué guarda cada tabla está en `CAPAS.md`.

# COMMAND ----------

import sys
from datetime import datetime
from pathlib import Path

ruta = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
RAIZ = Path(f"/Workspace{ruta}").parent.parent  # la carpeta del repositorio
sys.path.insert(0, str(RAIZ))

import correr
from canasta import gold, readme, silver
from canasta.motor import MotorDatabricks

CATALOGO = "workspace"
ARCHIVOS = f"/Volumes/{CATALOGO}/canasta_bronze/archivos"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Tablas y configuración
# MAGIC
# MAGIC Crea lo que falte y actualiza `publicaciones` y `canastas` con los archivos de `config`.

# COMMAND ----------

spark.sql(f"USE CATALOG {CATALOGO}")
motor = MotorDatabricks(spark)
publicaciones, productos = correr.preparar(motor, RAIZ)
spark.sql("CREATE VOLUME IF NOT EXISTS canasta_bronze.archivos")
dbutils.fs.mkdirs(f"{ARCHIVOS}/respuestas")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Bronze
# MAGIC
# MAGIC Un archivo por carga, con las respuestas completas de las tiendas. Auto Loader recuerda en `control` cuáles ya leyó y toma solo los nuevos.

# COMMAND ----------

(spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "json")
    .schema(spark.table("canasta_bronze.respuestas").schema)
    .load(f"{ARCHIVOS}/respuestas")
    .writeStream
    .option("checkpointLocation", f"{ARCHIVOS}/control")
    .trigger(availableNow=True)
    .toTable("canasta_bronze.respuestas")
    .awaitTermination())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Silver
# MAGIC
# MAGIC Limpia las cargas que el historial aún no tiene. Si un día llegó sin bronze, toma sus precios de `datos/precios`.

# COMMAND ----------

ultimas, fechas = correr.ultimas_cargas(motor), set()
for fila in motor.consultar("SELECT DISTINCT carga_id FROM canasta_bronze.respuestas ORDER BY carga_id"):
    carga_id = fila["carga_id"]
    fecha = datetime.strptime(carga_id[:8], "%Y%m%d").date()
    if carga_id > ultimas.get(fecha, ""):
        respuestas = motor.consultar(f"SELECT * FROM canasta_bronze.respuestas WHERE carga_id = '{carga_id}'")
        precios, rechazados = silver.cargar(motor, respuestas, publicaciones, fecha)
        print(f"carga {carga_id}: {len(precios)} precios y {len(rechazados)} rechazados, desde bronze")
        fechas.add(fecha)
for fecha in correr.cargar_historial(motor, RAIZ):
    print(f"{fecha}: desde datos/precios")
    fechas.add(fecha)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Gold
# MAGIC
# MAGIC Calcula las fechas que cambiaron, las que falten y siempre la última.

# COMMAND ----------

fechas.update(f["fecha"] for f in motor.consultar("""
    SELECT DISTINCT fecha FROM canasta_silver.precios
    WHERE fecha = (SELECT MAX(fecha) FROM canasta_silver.precios)
       OR fecha NOT IN (SELECT fecha FROM canasta_gold.costo_por_cantidad)"""))
for fecha in sorted(fechas):
    gold.cargar(motor, fecha, productos, list(readme.TIENDAS))
motor.guion(RAIZ / "sql/gold.sql")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Resultado

# COMMAND ----------

TABLAS = ["canasta_bronze.respuestas", "canasta_silver.publicaciones", "canasta_silver.precios", "canasta_silver.rechazados", "canasta_silver.canastas",
          "canasta_gold.costo_por_cantidad", "canasta_gold.historial_precios", "canasta_gold.packs", "canasta_gold.canasta_diaria"]
display(spark.sql(" UNION ALL ".join(f"SELECT '{t}' AS tabla, COUNT(*) AS filas FROM {t}" for t in TABLAS)))

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM canasta_gold.canasta_diaria
# MAGIC WHERE fecha = (SELECT MAX(fecha) FROM canasta_gold.canasta_diaria)
# MAGIC ORDER BY grupo, costo NULLS LAST
