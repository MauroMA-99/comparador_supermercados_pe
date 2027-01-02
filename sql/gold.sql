-- ¿Cómo cambió el precio en el tiempo, por tienda?
CREATE OR REPLACE VIEW canasta_gold.historial_precios AS
WITH precios AS (
  SELECT fecha, tienda, producto, cantidad, tipo, precio_total, precio_unidad, publicacion_id,
         LAG(fecha) OVER (PARTITION BY publicacion_id, cantidad ORDER BY fecha) AS fecha_anterior,
         LAG(precio_unidad) OVER (PARTITION BY publicacion_id, cantidad ORDER BY fecha) AS unidad_anterior
  FROM canasta_silver.precios
)
SELECT fecha, tienda, producto, cantidad, tipo, precio_total, precio_unidad, fecha_anterior, unidad_anterior,
       CAST(ROUND((precio_unidad / unidad_anterior - 1) * 100, 1) AS DECIMAL(10,1)) AS cambio_pct,
       publicacion_id
FROM precios;

-- ¿El pack conviene? Lo compara con la misma cantidad suelta en la misma tienda.
CREATE OR REPLACE VIEW canasta_gold.packs AS
SELECT p.fecha, p.tienda, p.producto, p.cantidad AS unidades,
       p.precio_total AS precio_pack,
       CAST(s.precio_total * p.cantidad AS DECIMAL(10,2)) AS costo_suelto,
       CAST(s.precio_total * p.cantidad - p.precio_total AS DECIMAL(10,2)) AS ahorro,
       s.precio_total * p.cantidad > p.precio_total AS conviene
FROM canasta_silver.precios p
JOIN canasta_silver.precios s
  ON s.fecha = p.fecha AND s.tienda = p.tienda AND s.producto = p.producto AND s.tipo = 'unidad'
WHERE p.tipo = 'pack' AND p.disponible AND s.disponible;

-- ¿En qué tienda sale más barata la misma compra? Una fila por canasta y tienda.
-- pct_mas_caro compara con la tienda más barata del día; cambio_pct, con el primer día en que esa tienda tuvo todo.
CREATE OR REPLACE VIEW canasta_gold.canasta_diaria AS
WITH costos AS (
  SELECT c.fecha, k.grupo, c.tienda, CAST(SUM(c.costo_total) AS DECIMAL(10,2)) AS costo, COUNT(c.costo_total) = COUNT(*) AS completa
  FROM canasta_gold.costo_por_cantidad c
  JOIN canasta_silver.canastas k ON k.producto = c.producto AND k.cantidad = c.cantidad
  GROUP BY c.fecha, k.grupo, c.tienda
), menores AS (
  SELECT fecha, grupo, MIN(costo) AS costo FROM costos WHERE completa GROUP BY fecha, grupo
), inicio AS (
  SELECT grupo, tienda, MIN(fecha) AS fecha FROM costos WHERE completa GROUP BY grupo, tienda
)
SELECT c.fecha, c.grupo, c.tienda,
       CASE WHEN c.completa THEN c.costo END AS costo,
       c.completa,
       CASE WHEN c.completa THEN CAST(ROUND((c.costo / m.costo - 1) * 100, 1) AS DECIMAL(10,1)) END AS pct_mas_caro,
       CASE WHEN c.completa THEN CAST(ROUND((c.costo / d.costo - 1) * 100, 2) AS DECIMAL(10,2)) END AS cambio_pct
FROM costos c
LEFT JOIN menores m ON m.fecha = c.fecha AND m.grupo = c.grupo
LEFT JOIN inicio i ON i.grupo = c.grupo AND i.tienda = c.tienda
LEFT JOIN costos d ON d.grupo = i.grupo AND d.tienda = i.tienda AND d.fecha = i.fecha
