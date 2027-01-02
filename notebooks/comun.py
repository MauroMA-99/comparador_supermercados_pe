# Databricks notebook source
# MAGIC %md
# MAGIC # Lo que usan los cinco pasos
# MAGIC
# MAGIC Encuentra la carpeta del repositorio y prepara el acceso a las tablas. No se corre solo: los demás notebooks lo llaman con `%run`.

# COMMAND ----------

import sys
from datetime import date, datetime
from pathlib import Path

ruta = dbutils.notebook.entry_point.getDbutils().notebook().getContext().notebookPath().get()
RAIZ = Path(f"/Workspace{ruta}").parent.parent  # la carpeta del repositorio
sys.path.insert(0, str(RAIZ))

import correr
from canasta import bronze, gold, readme, silver
from canasta.motor import MotorDatabricks

CATALOGO = "workspace"
ARCHIVOS = f"/Volumes/{CATALOGO}/canasta_bronze/archivos"

spark.sql(f"USE CATALOG {CATALOGO}")
motor = MotorDatabricks(spark)
