CREATE SCHEMA IF NOT EXISTS canasta_bronze;
CREATE SCHEMA IF NOT EXISTS canasta_silver;
CREATE SCHEMA IF NOT EXISTS canasta_gold;

-- Bronze: una fila por página leída. Solo se agregan filas. capturado_en va en hora de Perú, sin zona.
CREATE TABLE IF NOT EXISTS canasta_bronze.respuestas (
  carga_id STRING, capturado_en TIMESTAMP_NTZ, tienda STRING, publicacion_id STRING,
  url STRING, estado_http INT, respuesta STRING
);

-- Silver: qué página es qué producto (config/publicaciones.csv).
-- url es lo que lee el programa; pagina, lo que ve una persona.
CREATE TABLE IF NOT EXISTS canasta_silver.publicaciones (
  publicacion_id STRING, tienda STRING, producto STRING, unidades_por_pack INT,
  contenido STRING, codigo_barras STRING, url STRING, pagina STRING
);

-- Silver: el historial de precios. Clave: fecha + publicacion_id + cantidad.
CREATE TABLE IF NOT EXISTS canasta_silver.precios (
  fecha DATE, tienda STRING, producto STRING, cantidad INT, tipo STRING,
  precio_total DECIMAL(10,2), precio_unidad DECIMAL(10,4), precio_regular DECIMAL(10,2),
  precio_tarjeta DECIMAL(10,2), disponible BOOLEAN, publicacion_id STRING, carga_id STRING
);

CREATE TABLE IF NOT EXISTS canasta_silver.rechazados (
  fecha DATE, carga_id STRING, publicacion_id STRING, tienda STRING, producto STRING, motivo STRING
);

-- Silver: qué lleva cada canasta (config/productos.csv): la básica y una por grupo, como Menestras o Lácteos.
CREATE TABLE IF NOT EXISTS canasta_silver.canastas (grupo STRING, producto STRING, cantidad INT);

CREATE TABLE IF NOT EXISTS canasta_gold.costo_por_cantidad (
  fecha DATE, producto STRING, cantidad INT, tienda STRING,
  costo_total DECIMAL(10,2), costo_unidad DECIMAL(10,4), es_mas_barato BOOLEAN
)
