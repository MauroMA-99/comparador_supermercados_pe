# Databricks notebook source
# MAGIC %md
# MAGIC # 1. Preparar
# MAGIC
# MAGIC Crea las tablas y el volumen que falten, y actualiza `publicaciones` y `canastas` con los archivos de `config`.
# MAGIC
# MAGIC También completa el historial con los días de `datos/precios` que aún no estén en la tabla `precios`.

# COMMAND ----------

# MAGIC %run ./comun

# COMMAND ----------

correr.preparar(motor, RAIZ)
spark.sql("CREATE VOLUME IF NOT EXISTS canasta_bronze.archivos")
dbutils.fs.mkdirs(f"{ARCHIVOS}/respuestas")

fechas = [str(f) for f in correr.cargar_historial(motor, RAIZ)]
dbutils.jobs.taskValues.set(key="fechas", value=fechas)  # gold las vuelve a calcular
print("Días tomados de datos/precios:", ", ".join(fechas) or "ninguno")
