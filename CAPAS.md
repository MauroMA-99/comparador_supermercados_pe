# Las tres capas del proyecto

[← Volver a los precios](README.md)

Los precios pasan por tres capas: bronze, silver y gold. Cada una parte de lo que dejó la anterior y lo entrega más listo para usar. A este orden se le llama [arquitectura medallion](https://docs.databricks.com/aws/en/lakehouse/medallion).

<img src="docs/capas.svg" width="520" alt="Recorrido de un precio: las cinco tiendas en línea, bronze, silver, gold y el README">

Dos palabras que se repiten abajo:

- **Publicación:** la página de un producto en una tienda. Todas están anotadas en [`config/publicaciones.csv`](config/publicaciones.csv).
- **Carga:** una corrida completa del programa. Se identifica con la fecha y la hora en que empezó, como `20270101-183605`.

Para verlo con datos reales, sigamos un producto por las tres capas: **el aceite Primor Clásico de 1.8 L en Makro, el 1 de enero de 2027**.

## 🥉 Bronze: lo que respondió la tienda

**Qué hace:** abre cada publicación y guarda la respuesta completa, sin corregir nada.

**Para qué sirve:** el precio de ayer ya no está en la web. Si aparece un error al leerlo, se vuelve a procesar esta copia.

Esto respondió Makro, recortado a lo que se usa:

```json
[{
  "productName": "Aceite Vegetal PRIMOR Clásico Botella 1.8L",
  "CantidadBiPrecioMK": ["3"],
  "items": [{
    "ean": "7750243059381",
    "sellers": [{"commertialOffer": {
      "Price": 17.0,
      "PromotionTeasers": [{
        "Name": "MAKRO-Bi-Precio|Vigente Oculto",
        "Effects": {"Parameters": [
          {"Name": "PromotionalPriceTableItemsDiscount", "Value": "0.80"}
        ]}
      }]
    }}]
  }]
}]
```

Ahí están los tres datos que importan: el precio (17.00), desde cuántas unidades baja (3) y cuánto baja cada una (0.80).

**Tabla:** `canasta_bronze.respuestas`, con una fila por publicación en cada carga.

**Código:** [`canasta/bronze.py`](canasta/bronze.py)

## 🥈 Silver: precios limpios

**Qué hace:**

1. Comprueba que la página siga siendo del mismo producto: el peso, las unidades por pack y el código de barras, si la tienda lo publica.
2. Saca el precio normal y, si hay, el precio por cantidad.
3. Calcula a cuánto sale cada unidad.
4. Lo que no pasa la revisión se aparta en `rechazados`, con el motivo.

**Para qué sirve:** cada tienda responde a su manera. Aquí las cinco quedan con el mismo formato.

De la respuesta de Makro salen dos filas:

```
fecha       tienda  producto               cantidad  tipo     precio_total  precio_unidad  precio_regular  precio_tarjeta  disponible  publicacion_id  carga_id
2027-01-01  Makro   Aceite Primor Clásico         1  unidad          17.00        17.0000           17.00               —  true        makro-aceite-1  20270101-183605
2027-01-01  Makro   Aceite Primor Clásico         3  escalon         48.60        16.2000               —               —  true        makro-aceite-1  20270101-183605
```

La primera es el precio de una botella. La segunda es el precio por cantidad: desde 3 botellas, cada una baja 0.80. Entonces 17.00 − 0.80 = 16.20, y 3 × 16.20 = 48.60.

La columna `tipo` dice de qué precio se trata:

- `unidad`: una sola.
- `pack`: un paquete cerrado, como el de 6 latas.
- `escalon`: desde esa cantidad, todas las unidades bajan de precio.
- `promo`: esa cantidad por un precio fijo, como 2 por 44.90. La tercera se paga a precio normal.

**Tablas:** `canasta_silver.precios` es **el historial**: suma los precios de cada día, por producto y por tienda. Además están `rechazados`, `publicaciones` y `canasta`.

**Código:** [`canasta/silver.py`](canasta/silver.py)

## 🥇 Gold: listo para responder

**Qué hace:** calcula lo mínimo que pagas por cada cantidad en cada tienda. Prueba todas las combinaciones de unidades sueltas, packs y precios por cantidad, y marca la tienda más barata.

**Para qué sirve:** responde «¿dónde me sale más barato?» sin hacer más cuentas.

Del aceite en Makro salen tres filas:

```
fecha       producto               cantidad  tienda  costo_total  costo_unidad  es_mas_barato
2027-01-01  Aceite Primor Clásico         1  Makro         17.00       17.0000  true
2027-01-01  Aceite Primor Clásico         2  Makro         34.00       17.0000  true
2027-01-01  Aceite Primor Clásico         3  Makro         48.60       16.2000  true
```

Para 2 botellas todavía no hay descuento: 2 × 17.00 = 34.00. Para 3 se usa el precio por cantidad de silver: 48.60.

**Tabla y vistas:**

- `costo_por_cantidad`: los cuadros del README.
- `historial_precios`: cuánto cambió cada precio desde la fecha anterior.
- `packs`: si el pack conviene frente a comprar suelto en la misma tienda.
- `canasta_diaria`: cuánto cuesta en cada tienda una canasta de 1 arroz, 1 aceite, 2 fideos, 6 leches y 6 atunes.

**Código:** [`canasta/gold.py`](canasta/gold.py) y [`sql/gold.sql`](sql/gold.sql)

## Qué pasa si algo sale mal

- **Dos cargas en un mismo día:** los precios nuevos reemplazan a los de ese día. No se duplican.
- **Una tienda no responde:** tras dos páginas fallidas se la deja tranquila hasta la próxima carga. En el README sale «sin dato hoy» y los días anteriores no se tocan.
- **La página cambió de producto:** no entra al historial. Queda en `rechazados` con el motivo.

## Dónde se guarda cada capa

Hoy el programa corre en GitHub Actions. El siguiente paso es llevar las tablas a Databricks con los mismos nombres.

```
capa    hoy, en GitHub                           después, en Databricks
bronze  archivo adjunto a cada carga (90 días)   tabla canasta_bronze.respuestas
silver  un archivo por día en datos/precios      tabla canasta_silver.precios
gold    se recalcula en cada carga               tabla y vistas de canasta_gold
```

El SQL ya se probó en Spark, el motor de Databricks. Al pasar las tablas solo cambia [`canasta/motor.py`](canasta/motor.py).

## Para agregar un producto

No hace falta tocar el código:

1. Una fila en [`config/productos.csv`](config/productos.csv): nombre, foto y las cantidades que saldrán en su cuadro.
2. Una fila por cada página en [`config/publicaciones.csv`](config/publicaciones.csv): tienda, unidades por pack, peso, código de barras y dirección.

Cada página lleva su propio código de barras, porque algunas tiendas usan otro para el mismo producto.

## Para correrlo

```
pip install -r requirements.txt
python correr.py              lee las tiendas y actualiza todo
python correr.py --sin-red    rehace los cuadros con los precios ya guardados
python -m pytest pruebas      comprueba que todo funcione
```
