# Databricks notebook source
# MAGIC %md
# MAGIC # 3. Bronze
# MAGIC
# MAGIC Pasa a la tabla `respuestas` los archivos nuevos del volumen. Auto Loader recuerda en `control` cuáles ya leyó.

# COMMAND ----------

# MAGIC %run ./comun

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

display(spark.sql("SELECT carga_id, COUNT(*) AS paginas FROM canasta_bronze.respuestas GROUP BY carga_id ORDER BY carga_id DESC"))
