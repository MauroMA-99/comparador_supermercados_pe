# Databricks notebook source
# MAGIC %md
# MAGIC # 4. Silver
# MAGIC
# MAGIC Convierte en precios limpios las cargas que el historial aún no tiene. Los precios nuevos reemplazan, página por página, a los que había de ese día.
# MAGIC
# MAGIC Lo que no pasa la revisión queda en `rechazados`, con su motivo.

# COMMAND ----------

# MAGIC %run ./comun

# COMMAND ----------

publicaciones, _ = correr.leer_configuracion(RAIZ)
ultimas, fechas = correr.ultimas_cargas(motor), set()
for fila in motor.consultar("SELECT DISTINCT carga_id FROM canasta_bronze.respuestas ORDER BY carga_id"):
    carga_id = fila["carga_id"]
    fecha = datetime.strptime(carga_id[:8], "%Y%m%d").date()
    if carga_id > ultimas.get(fecha, ""):
        respuestas = motor.consultar(f"SELECT * FROM canasta_bronze.respuestas WHERE carga_id = '{carga_id}'")
        precios, rechazados = silver.cargar(motor, respuestas, publicaciones, fecha)
        fechas.add(str(fecha))
        print(f"Carga {carga_id}: {len(precios)} precios y {len(rechazados)} rechazados")
if not fechas:
    print("No hay cargas nuevas")
dbutils.jobs.taskValues.set(key="fechas", value=sorted(fechas))  # gold las vuelve a calcular
