# Databricks notebook source
# MAGIC %md
# MAGIC # 5. Gold
# MAGIC
# MAGIC Calcula lo mínimo que cuesta cada cantidad en cada tienda, para los días que cambiaron, los que falten y siempre el último. Las otras tres son vistas.

# COMMAND ----------

# MAGIC %run ./comun

# COMMAND ----------

_, productos = correr.leer_configuracion(RAIZ)
cambiaron = [f for paso in ("preparar", "silver") for f in dbutils.jobs.taskValues.get(taskKey=paso, key="fechas", default=[], debugValue=[])]
fechas = {date.fromisoformat(f) for f in cambiaron} | {f["fecha"] for f in motor.consultar("""
    SELECT DISTINCT fecha FROM canasta_silver.precios
    WHERE fecha = (SELECT MAX(fecha) FROM canasta_silver.precios)
       OR fecha NOT IN (SELECT fecha FROM canasta_gold.costo_por_cantidad)""")}
for fecha in sorted(fechas):
    gold.cargar(motor, fecha, productos, list(readme.TIENDAS))
motor.guion(RAIZ / "sql/gold.sql")
print("Días calculados:", ", ".join(map(str, sorted(fechas))))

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
