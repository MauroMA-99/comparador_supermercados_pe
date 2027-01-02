# Databricks notebook source
# MAGIC %md
# MAGIC # 2. Leer las tiendas
# MAGIC
# MAGIC Abre cada página y deja las respuestas en un archivo del volumen, tal como llegan.
# MAGIC
# MAGIC Si no puede abrir ninguna, este paso queda en rojo y los demás siguen con lo que ya había.

# COMMAND ----------

# MAGIC %run ./comun

# COMMAND ----------

publicaciones, _ = correr.leer_configuracion(RAIZ)
ahora = datetime.now(bronze.LIMA)
carga_id = ahora.strftime("%Y%m%d-%H%M%S")
respuestas = correr.leer(publicaciones, carga_id, ahora.date())
abiertas = [r for r in respuestas if r["estado_http"] in (200, 206)]

for tienda in readme.TIENDAS:
    de_la_tienda = lambda filas: sum(r["tienda"] == tienda for r in filas)
    print(f"{tienda}: {de_la_tienda(abiertas)} de {de_la_tienda(respuestas)} páginas abiertas")
falla = next((r for r in respuestas if r not in abiertas), None)
if falla:
    print(f"Primera falla, en {falla['tienda']} (estado {falla['estado_http']}): {falla['respuesta'][:300]}")
if not abiertas:
    raise RuntimeError("No se pudo abrir ninguna tienda desde Databricks.")

correr.guardar_respuestas(f"{ARCHIVOS}/respuestas", carga_id, respuestas)
