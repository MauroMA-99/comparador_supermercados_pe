# Las tres capas y sus tablas

[← Volver a los precios](README.md)

Los precios pasan por tres capas en Databricks: bronze, silver y gold. Cada una parte de lo que dejó la anterior y lo entrega más listo para usar. A este orden se le llama [arquitectura medallion](https://docs.databricks.com/aws/en/lakehouse/medallion).

El recorrido lo hace un [job](https://docs.databricks.com/aws/en/jobs/) de cinco pasos. Cada paso es un notebook y empieza cuando termina el anterior:

| Paso | Qué hace | Ejemplo: aceite Primor Clásico 1.8 L en Makro |
|:--|:--|:--|
| [**preparar**](notebooks/preparar.py) | Crea los esquemas, las tablas y el volumen que falten, y guarda la configuración. | |
| [**leer_tiendas**](notebooks/leer_tiendas.py) | Abre cada página de Makro, Plaza Vea, Metro, Tottus y Wong, y deja las respuestas en un archivo del volumen. | `20270101-231348.jsonl.gz` |
| [**bronze**](notebooks/bronze.py) | Pasa ese archivo a una tabla, sin tocar nada. | `{"Price": 17.0, … "Value": "0.80"}` |
| [**silver**](notebooks/silver.py) | Revisa cada respuesta y la deja en precios limpios, con un mismo formato. | 1 botella: 17.00<br>3 botellas: 48.60 (16.20 c/u) |
| [**gold**](notebooks/gold.py) | Calcula lo mínimo que pagas por cada cantidad. | 1 botella: 17.00<br>2 botellas: 34.00<br>3 botellas: 48.60 |

Está programado todos los días a la 1:00 a. m. de Perú. Su configuración está en [`databricks/job.yml`](databricks/job.yml).

Abajo está cada tabla con todas sus columnas y filas reales de la carga del 1 de enero de 2027, 11:13 p. m. Son ejemplos fijos, para explicar cada columna: los precios del día están en el [README](README.md). Si un ejemplo es inventado, lo dice.

Cuatro palabras que se repiten:

- **Publicación:** la página de un producto en una tienda. El aceite Primor tiene cinco, una por supermercado.
- **Carga:** una corrida completa del job. Su nombre es la fecha y la hora en que empezó. `20270101-231348` es la del 1 de enero de 2027 a las 11:13:48 p. m.
- **Clave:** las columnas que, juntas, no se repiten. Con ellas se ubica una sola fila.
- **Vista:** una consulta guardada. Se calcula cada vez que se abre.

## Las nueve tablas

```
capa    tabla               filas  cada fila es
bronze  respuestas            211  una página leída en una carga
silver  publicaciones         211  una página que se vigila
silver  precios               251  un precio de una página en un día
silver  rechazados              0  una página que no pasó la revisión
silver  canastas               30  un producto de una canasta
gold    costo_por_cantidad    585  una cantidad de un producto en una tienda
gold    historial_precios     251  un precio y cuánto cambió
gold    packs                  28  un pack frente a comprar suelto
gold    canasta_diaria         30  una canasta en una tienda
```

<sub>En el celular, desliza cada cuadro hacia un lado para verlo completo.</sub>

Las tres últimas son vistas. En SQL, cada nombre lleva adelante su capa: `canasta_bronze.respuestas`, `canasta_silver.precios`, `canasta_gold.packs`.

**Ir a:** [respuestas](#respuestas) · [publicaciones](#publicaciones) · [precios](#precios) · [rechazados](#rechazados) · [canastas](#canastas) · [costo_por_cantidad](#costo_por_cantidad) · [historial_precios](#historial_precios) · [packs](#packs) · [canasta_diaria](#canasta_diaria) · [cómo se unen](#cómo-se-unen)

## 🥉 Bronze: lo que respondió la tienda

Abre cada página y guarda la respuesta completa, sin corregir nada. El precio de ayer ya no está en la web: si aparece un error al leerlo, se vuelve a procesar esta copia.

`leer_tiendas` deja un archivo por carga en el volumen `archivos`. Después, [Auto Loader](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/) pasa a la tabla solo los archivos nuevos: recuerda cuáles ya leyó.

Código: [`notebooks/leer_tiendas.py`](notebooks/leer_tiendas.py), [`notebooks/bronze.py`](notebooks/bronze.py) y [`canasta/bronze.py`](canasta/bronze.py)

### `respuestas`

Lo que devolvió cada página. Cada carga agrega 211 filas; las anteriores no se tocan.

**Clave:** `carga_id` + `publicacion_id`

```
columna         qué guarda                                      tipo
carga_id        carga en la que se leyó                         STRING
capturado_en    momento en que se leyó la página, hora de Perú  TIMESTAMP_NTZ
tienda          supermercado                                    STRING
publicacion_id  página leída                                    STRING
url             dirección que abrió el job                      STRING
estado_http     cómo respondió la tienda: 200 si cargó bien     INT
respuesta       todo lo que devolvió la página, sin tocar       STRING
```

Dos de las 211 filas:

```
carga_id         capturado_en         tienda  publicacion_id   url                                                estado_http  respuesta
20270101-231348  2027-01-01 23:13:51  Makro   makro-aceite-1   https://www.makro.plazavea.com.pe/api/catalog_sy…          200  [{"productId":"100091888","productName":"Aceite Vegetal PRIMOR Clásico Bot…
20270101-231348  2027-01-01 23:18:45  Tottus  tottus-aceite-1  https://www.tottus.com.pe/tottus-pe/articulo/119…          200  <!DOCTYPE html><html lang="es"><head><meta name="viewport"…
```

`estado_http` dice cómo fue la lectura:

- `200` o `206`: la página cargó bien.
- `0`: la tienda no respondió.
- Otro número: el error que dio la tienda. Con `404`, la página ya no existe.

`respuesta` es la columna más pesada:

- Makro, Plaza Vea, Metro y Wong tienen una dirección que entrega solo los datos del producto, en JSON. La del aceite en Makro son 11,010 caracteres.
- En Tottus se lee la página web entera: 1,212,892 caracteres. Los datos del producto vienen adentro, en un bloque JSON.

Las 211 respuestas comprimidas ocupan 8.3 MB.

De la respuesta de Makro se usa esto:

```json
[{
  "productName": "Aceite Vegetal PRIMOR Clásico Botella 1.8L",
  "CantidadBiPrecioMK": ["3"],
  "items": [{
    "ean": "7750243059381",
    "sellers": [{
      "sellerId": "1",
      "commertialOffer": {
        "Price": 17.0,
        "ListPrice": 17.0,
        "IsAvailable": true,
        "PromotionTeasers": [{
          "Name": "MAKRO-Bi-Precio|Vigente Oculto",
          "Effects": {"Parameters": [
            {"Name": "PromotionalPriceTableItemsDiscount", "Value": "0.80"}
          ]}
        }]
      }
    }]
  }]
}]
```

Y así pasa a silver:

- `productName`: se revisa que diga 1.8 L y que sea una sola botella.
- `ean`: se compara con el código de barras esperado.
- `sellerId`: `1` es la propia tienda. Otro valor es un vendedor externo, y no entra.
- `Price`, `ListPrice` e `IsAvailable`: pasan a `precio_total`, `precio_regular` y `disponible`.
- `CantidadBiPrecioMK` y `PromotionalPriceTableItemsDiscount`: desde 3 botellas, cada una baja 0.80.

## 🥈 Silver: precios limpios

Cada tienda responde a su manera. Aquí las cinco quedan con el mismo formato. `publicaciones` y `canastas` salen de archivos que se llenan a mano; `precios` y `rechazados` se llenan en cada carga.

Código: [`notebooks/silver.py`](notebooks/silver.py) y [`canasta/silver.py`](canasta/silver.py)

### `publicaciones`

Qué páginas se leen y qué producto debe haber en cada una. Sale de [`config/publicaciones.csv`](config/publicaciones.csv).

**Clave:** `publicacion_id`

```
columna            qué guarda                                           tipo
publicacion_id     nombre corto de la página: tienda-producto-unidades  STRING
tienda             supermercado                                         STRING
producto           a qué producto corresponde                           STRING
unidades_por_pack  cuántas unidades trae: 1 si se vende suelta          INT
contenido          peso, volumen o cantidad que debe decir el nombre    STRING
codigo_barras      código de barras que le corresponde                  STRING
url                dirección que lee el job                             STRING
pagina             dirección que abre una persona                       STRING
```

Tres de las 211 filas:

```
publicacion_id       tienda  producto                     unidades_por_pack  contenido  codigo_barras  url                                                pagina
makro-aceite-1       Makro   Aceite Primor Clásico                        1  1.8l       7750243059381  https://www.makro.plazavea.com.pe/api/catalog_sy…  https://www.makro.plazavea.com.pe/aceite-vegetal…
makro-lavavajilla-1  Makro   Lavavajilla Ayudín 3X Poder                  1  900ml      7759918006590  https://www.makro.plazavea.com.pe/api/catalog_sy…  https://www.makro.plazavea.com.pe/lavavajilla-li…
makro-lavavajilla-2  Makro   Lavavajilla Ayudín 3X Poder                  2  900ml      7759918006620  https://www.makro.plazavea.com.pe/api/catalog_sy…  https://www.makro.plazavea.com.pe/lavavajilla-li…
```

El Ayudín tiene dos páginas en Makro: la botella suelta y el pack de 2. Cada una tiene su código de barras y su precio.

`codigo_barras` está vacío en 17 páginas, porque la tienda no lo publica. Ahí se revisan solo el peso y las unidades.

### `precios`

**El historial.** Todos los precios de todas las páginas, día por día. Gold se calcula con esta tabla.

**Clave:** `fecha` + `publicacion_id` + `cantidad`

```
columna         qué guarda                                         tipo
fecha           día de la carga, hora de Perú                      DATE
tienda          supermercado                                       STRING
producto        producto                                           STRING
cantidad        cuántas unidades te llevas con ese precio          INT
tipo            unidad, pack, escalon o promo                      STRING
precio_total    lo que pagas por esa cantidad, en soles            DECIMAL(10,2)
precio_unidad   precio_total ÷ cantidad                            DECIMAL(10,4)
precio_regular  precio de lista, sin la oferta del día             DECIMAL(10,2)
precio_tarjeta  precio si pagas con la tarjeta que pide la tienda  DECIMAL(10,2)
disponible      si se podía comprar en ese momento                 BOOLEAN
publicacion_id  página de donde salió                              STRING
carga_id        carga que lo guardó                                STRING
```

Cinco de las 251 filas (— es una celda vacía):

```
fecha       tienda  producto                         cantidad  tipo     precio_total  precio_unidad  precio_regular  precio_tarjeta  disponible  publicacion_id       carga_id
2027-01-01  Makro   Aceite Primor Clásico                   1  unidad          17.00        17.0000           17.00               —  true        makro-aceite-1       20270101-231348
2027-01-01  Makro   Aceite Primor Clásico                   3  escalon         48.60        16.2000               —               —  true        makro-aceite-1       20270101-231348
2027-01-01  Makro   Lavavajilla Ayudín 3X Poder             2  pack            28.40        14.2000           28.40               —  true        makro-lavavajilla-2  20270101-231348
2027-01-01  Tottus  Suavizante Downy Intense Floral         2  promo           44.90        22.4500               —               —  true        tottus-suavizante-1  20270101-231348
2027-01-01  Wong    Aceite Primor Clásico                   1  unidad          19.90        19.9000           19.90           18.91  true        wong-aceite-1        20270101-231348
```

Fila por fila:

- **Aceite en Makro, `unidad`:** una botella a precio normal.
- **Aceite en Makro, `escalon`:** desde 3 botellas, cada una baja 0.80. Entonces 17.00 − 0.80 = 16.20, y 3 × 16.20 = 48.60. La cuarta también sale a 16.20.
- **Ayudín en Makro, `pack`:** un paquete cerrado de 2 botellas. Cada una sale a 28.40 ÷ 2 = 14.20.
- **Downy en Tottus, `promo`:** 2 por 44.90. Cada una sale a 44.90 ÷ 2 = 22.45, pero la tercera se paga a precio normal.
- **Aceite en Wong, `unidad`:** 19.90 para cualquiera y 18.91 con la tarjeta que pide la tienda.

Sobre tres columnas:

- `precio_regular` es más alto que `precio_total` cuando hay oferta. El aceite en Metro está a 17.50 y su precio regular es 19.75.
- `precio_tarjeta` se guarda, pero no entra a los cuadros del README. Ahí va lo que paga cualquiera.
- `disponible`: si es `false`, el precio se guarda y tampoco entra a los cuadros.

**Por qué hay 251 filas si se leen 211 páginas:** cada página da un precio normal (179 `unidad` y 32 `pack`), y 40 dan además un precio por cantidad (35 `escalon` y 5 `promo`). 211 + 40 = 251. Cada día se suman otras tantas.

**Antes de guardar un precio se revisa que la página:**

1. haya cargado;
2. sea del mismo producto: peso, unidades y código de barras;
3. sea del propio supermercado, no de un vendedor externo;
4. tenga precio.

Si falla algo, va a `rechazados`.

Para ver cómo cambia un precio en el tiempo:

```sql
SELECT fecha, precio_total
FROM canasta_silver.precios
WHERE publicacion_id = 'makro-aceite-1' AND cantidad = 1
ORDER BY fecha
```

### `rechazados`

Las páginas que no pasaron la revisión, con el motivo. Aquí se busca por qué falta un precio.

**Clave:** `fecha` + `publicacion_id`

```
columna         qué guarda                          tipo
fecha           día de la carga                     DATE
carga_id        carga en la que se leyó             STRING
publicacion_id  página que no pasó                  STRING
tienda          supermercado                        STRING
producto        producto que se esperaba encontrar  STRING
motivo          por qué no pasó                     STRING
```

En esta carga no hubo ninguna. Ejemplo inventado: así quedaría si la página del aceite en Makro pasara a vender la botella de 900 ml.

```
fecha       carga_id         publicacion_id  tienda  producto               motivo
2027-01-01  20270101-231348  makro-aceite-1  Makro   Aceite Primor Clásico  peso distinto: se esperaba 1.8l y dice 'Aceite Vegetal PRIMOR Clásico Botella 900ml'
```

Los motivos:

- `la página no cargó`: la tienda no respondió o dio un error.
- `la tienda no muestra el producto`: lo quitó de su web.
- `peso distinto`, `pack distinto` o `código de barras distinto`: ahora es otro producto.
- `no lo vende la propia tienda`: lo ofrece un vendedor externo.
- `sin stock`: la tienda no da precio.
- `respuesta inesperada`: la tienda cambió el formato de su página.

### `canastas`

Qué productos lleva cada canasta y cuántas unidades de cada uno. Una canasta es una compra fija: sirve para comparar siempre lo mismo. Hay seis: la básica y una por cada grupo del README.

Sale de tres columnas de [`config/productos.csv`](config/productos.csv): `cantidad_canasta` para la básica, y `grupo` con `cantidad_grupo` para las demás.

**Clave:** `grupo` + `producto`

```
columna   qué guarda                                      tipo
grupo     canasta: Canasta básica, Menestras, Lácteos, …  STRING
producto  producto                                        STRING
cantidad  cuántas unidades lleva                          INT
```

Diez de las 30 filas:

```
grupo           producto                                  cantidad
Canasta básica  Arroz Extra Costeño                              1
Canasta básica  Aceite Primor Clásico                            1
Canasta básica  Fideos Don Vittorio spaghetti                    2
Canasta básica  Leche reconstituida entera Gloria                6
Canasta básica  Filete de atún Florida en aceite vegetal         6
Menestras       Arveja partida Costeño                           1
Menestras       Lenteja Costeño                                  1
Menestras       Frijol canario Costeño                           1
Menestras       Garbanzo Costeño                                 1
Menestras       Pallar Costeño                                   1
```

## 🥇 Gold: listo para responder

Cada tabla responde una pregunta, sin hacer más cuentas.

Código: [`notebooks/gold.py`](notebooks/gold.py), con [`canasta/gold.py`](canasta/gold.py) para la tabla y [`sql/gold.sql`](sql/gold.sql) para las tres vistas.

### `costo_por_cantidad`

**¿En qué tienda me sale más barato llevar esta cantidad?** Guarda lo mínimo que pagas en cada una. De aquí salen los cuadros del README.

**Clave:** `fecha` + `producto` + `cantidad` + `tienda`

```
columna        qué guarda                                     tipo
fecha          día de los precios                             DATE
producto       producto                                       STRING
cantidad       cuántas unidades quieres llevar                INT
tienda         supermercado                                   STRING
costo_total    lo mínimo que pagas por esa cantidad           DECIMAL(10,2)
costo_unidad   costo_total ÷ cantidad                         DECIMAL(10,4)
es_mas_barato  si es la tienda más barata, o empata con ella  BOOLEAN
```

Cinco de las 585 filas, las de 3 botellas de Ayudín:

```
fecha       producto                     cantidad  tienda     costo_total  costo_unidad  es_mas_barato
2027-01-01  Lavavajilla Ayudín 3X Poder         3  Makro            44.30       14.7667  true
2027-01-01  Lavavajilla Ayudín 3X Poder         3  Plaza Vea        48.50       16.1667  false
2027-01-01  Lavavajilla Ayudín 3X Poder         3  Metro            47.70       15.9000  false
2027-01-01  Lavavajilla Ayudín 3X Poder         3  Tottus           55.20       18.4000  false
2027-01-01  Lavavajilla Ayudín 3X Poder         3  Wong             53.50       17.8333  false
```

De dónde salen los 44.30 de Makro. Hay tres formas de llevar 3 botellas:

- Tres sueltas a precio normal: 3 × 15.90 = 47.70.
- Tres sueltas con el precio desde 2 botellas: 3 × 15.00 = 45.00.
- Un pack de 2 y una suelta: 28.40 + 15.90 = 44.30. Es la menor, y es la que se guarda.

`costo_total` queda vacío si en esa tienda no se puede llevar esa cantidad. Makro vende la leche solo en packs de 6 y de 12, así que 1, 2 y 3 latas no tienen costo ahí.

**Por qué son 585 filas:** entre los 37 productos hay 117 cantidades (el aceite tiene tres: 1, 2 y 3 botellas), y cada una se calcula en las 5 tiendas. 117 × 5 = 585.

### `historial_precios`

**¿Cuánto cambió cada precio?** Vista: es `precios` con el precio de la fecha anterior al lado.

**Clave:** `fecha` + `publicacion_id` + `cantidad`

```
columna          qué guarda                                  tipo
fecha            día del precio                              DATE
tienda           supermercado                                STRING
producto         producto                                    STRING
cantidad         cuántas unidades te llevas con ese precio   INT
tipo             unidad, pack, escalon o promo               STRING
precio_total     lo que pagas por esa cantidad               DECIMAL(10,2)
precio_unidad    precio_total ÷ cantidad                     DECIMAL(10,4)
fecha_anterior   la fecha anterior con precio de esa página  DATE
unidad_anterior  precio_unidad en esa fecha                  DECIMAL(10,4)
cambio_pct       cuánto subió o bajó cada unidad, en %       DECIMAL(10,1)
publicacion_id   página de donde salió                       STRING
```

Ejemplo inventado: al día siguiente, el aceite en Makro sube de 17.00 a 17.50.

```
fecha       tienda  producto               cantidad  tipo    precio_total  precio_unidad  fecha_anterior  unidad_anterior  cambio_pct  publicacion_id
2027-01-01  Makro   Aceite Primor Clásico         1  unidad         17.00        17.0000  —                             —           —  makro-aceite-1
2027-01-02  Makro   Aceite Primor Clásico         1  unidad         17.50        17.5000  2027-01-01              17.0000         2.9  makro-aceite-1
```

La botella subió 0.50, y 0.50 ÷ 17.00 = 2.9 %. La primera fila no tiene fecha anterior, por eso sus tres columnas están vacías.

### `packs`

**¿Conviene el pack o comprar suelto?** Vista: compara cada pack con las mismas unidades sueltas en la misma tienda.

**Clave:** `fecha` + `tienda` + `producto` + `unidades`

```
columna       qué guarda                                   tipo
fecha         día de los precios                           DATE
tienda        supermercado                                 STRING
producto      producto                                     STRING
unidades      cuántas trae el pack                         INT
precio_pack   lo que cuesta el pack                        DECIMAL(10,2)
costo_suelto  lo que cuestan esas mismas unidades sueltas  DECIMAL(10,2)
ahorro        costo_suelto − precio_pack                   DECIMAL(10,2)
conviene      si el pack sale más barato                   BOOLEAN
```

Dos de las 28 filas:

```
fecha       tienda  producto                         unidades  precio_pack  costo_suelto  ahorro  conviene
2027-01-01  Metro   Suavizante Downy Intense Floral         2        44.90         53.80    8.90  true
2027-01-01  Metro   Mayonesa AlaCena                        2        28.00         25.80   -2.20  false
```

- **Downy:** dos botellas sueltas cuestan 2 × 26.90 = 53.80 y el pack 44.90. Ahorras 8.90.
- **Mayonesa:** dos bolsas sueltas cuestan 2 × 12.90 = 25.80 y el pack 28.00. Pagas 2.20 más.

**Por qué son 28 filas si hay 32 packs:** cuatro no se pueden comparar, porque Makro no vende la unidad suelta. Son sus dos packs de leche y sus dos packs de atún.

### `canasta_diaria`

**¿En qué tienda sale más barata la misma compra?** Vista: suma lo que cuestan los productos de cada canasta. De aquí sale el resumen por tipo de artículo del README.

**Clave:** `fecha` + `grupo` + `tienda`

```
columna       qué guarda                                      tipo
fecha         día de los precios                              DATE
grupo         canasta                                         STRING
tienda        supermercado                                    STRING
costo         lo que cuesta la canasta completa               DECIMAL(10,2)
completa      si la tienda tiene todos sus productos          BOOLEAN
pct_mas_caro  cuánto más que en la tienda más barata, en %    DECIMAL(10,1)
cambio_pct    cambio desde su primer día completo, en %       DECIMAL(10,2)
```

Diez de las 30 filas:

```
fecha       grupo           tienda      costo  completa  pct_mas_caro  cambio_pct
2027-01-01  Canasta básica  Makro      107.20  true               0.0        0.00
2027-01-01  Canasta básica  Tottus     108.00  true               0.7        0.00
2027-01-01  Canasta básica  Plaza Vea  109.10  true               1.8        0.00
2027-01-01  Canasta básica  Metro      110.70  true               3.3        0.00
2027-01-01  Canasta básica  Wong       113.70  true               6.1        0.00
2027-01-01  Menestras       Makro       30.80  true               0.0        0.00
2027-01-01  Menestras       Metro       31.50  true               2.3        0.00
2027-01-01  Menestras       Wong        32.30  true               4.9        0.00
2027-01-01  Menestras       Plaza Vea       —  false                —           —
2027-01-01  Menestras       Tottus          —  false                —           —
```

- **Canasta básica en Makro:** 23.90 (1 arroz) + 17.00 (1 aceite) + 10.40 (2 fideos) + 22.90 (6 leches) + 33.00 (6 atunes) = 107.20.
- **Menestras en Wong:** 32.30 ÷ 30.80 = 1.049. Sale 4.9 % más que en Makro.
- **Menestras en Plaza Vea y Tottus:** el pallar de Plaza Vea está agotado, y Tottus solo vende la arveja y el garbanzo. La canasta queda incompleta y sin costo, para que no parezca la más barata.

`cambio_pct` compara con el primer día en que esa tienda tuvo la canasta completa. Ese día vale 0.

## Cómo se unen

Estas columnas guardan lo mismo en todas las tablas donde aparecen, y por ellas se unen:

- `publicacion_id`: en `respuestas`, `publicaciones`, `precios`, `rechazados` e `historial_precios`.
- `carga_id`: en `respuestas`, `precios` y `rechazados`.
- `producto`: en todas, menos `respuestas` y `canasta_diaria`.
- `tienda`: en todas, menos `canastas`.
- `grupo`: en `canastas` y `canasta_diaria`.
- `fecha`: en `precios`, `rechazados` y las cuatro de gold.

Así, cualquier precio se puede seguir hasta la respuesta exacta que dio la tienda:

```sql
SELECT p.cantidad, p.precio_total, r.capturado_en, r.url, r.respuesta
FROM canasta_silver.precios p
JOIN canasta_bronze.respuestas r
  ON r.carga_id = p.carga_id AND r.publicacion_id = p.publicacion_id
WHERE p.publicacion_id = 'makro-aceite-1' AND p.fecha = DATE '2027-01-01'
```

## Qué pasa si algo sale mal

- **Dos cargas en un mismo día:** los precios nuevos reemplazan a los de ese día. No se duplican.
- **Una tienda no responde:** tras dos páginas fallidas se la deja tranquila hasta la siguiente corrida. En el README sale «sin dato hoy» y los días anteriores no se tocan.
- **Ninguna tienda responde:** `leer_tiendas` queda en rojo. Los pasos que siguen corren igual, con lo que ya había.
- **Falla otro paso:** con [Repair run](https://docs.databricks.com/aws/en/jobs/repair-job-failures) se repite solo ese y los que vienen después.
- **Una página llega a medias:** se lee una vez más. Si sigue mal, queda en `rechazados` y las demás continúan.
- **La página cambió de producto:** no entra al historial. Queda en `rechazados` con el motivo.

## Dónde se guarda cada cosa

Todo está en el catálogo `workspace` de Databricks:

```
qué                    dónde                                                   tipo
archivo de cada carga  /Volumes/workspace/canasta_bronze/archivos/respuestas/  volumen
respuestas             workspace.canasta_bronze.respuestas                     tabla Delta
publicaciones          workspace.canasta_silver.publicaciones                  tabla Delta
precios                workspace.canasta_silver.precios                        tabla Delta
rechazados             workspace.canasta_silver.rechazados                     tabla Delta
canastas               workspace.canasta_silver.canastas                       tabla Delta
costo_por_cantidad     workspace.canasta_gold.costo_por_cantidad               tabla Delta
historial_precios      workspace.canasta_gold.historial_precios                vista
packs                  workspace.canasta_gold.packs                            vista
canasta_diaria         workspace.canasta_gold.canasta_diaria                   vista
```

`precios` guarda todos los días. Si en [`datos/precios`](datos/precios) hay un día que la tabla no tiene, `preparar` lo agrega.

## Para agregar un producto

No hace falta tocar el código:

1. Una fila en [`config/productos.csv`](config/productos.csv): nombre, marca, dibujo (un archivo de [`docs/dibujos`](docs/dibujos), sin el `.svg`) y las cantidades que se comparan. Otras tres columnas deciden dónde sale en el README. Si van vacías, solo se guardan sus precios:
   - `grupo`: en el cuadro de ese grupo, como Menestras.
   - `en_lista`: con `sí`, en la comparación producto por producto.
   - `orden_cuadro`: con un número, tiene su propio cuadro por cantidad.
2. Una fila por cada página en [`config/publicaciones.csv`](config/publicaciones.csv): tienda, unidades por pack, peso, código de barras y dirección.

Cada página lleva su propio código de barras, porque algunas tiendas usan otro para el mismo producto.

En la siguiente corrida, `preparar` guarda el producto y `leer_tiendas` ya lee sus páginas.

## Para correrlo

1. En Databricks, crea un job y abre su menú **⋮** > [**Switch to code version (YAML)**](https://docs.databricks.com/aws/en/jobs/configure-job).
2. Pega [`databricks/job.yml`](databricks/job.yml) y guarda.
3. Toca **Run now**.

El job toma los notebooks y el código directo de este repositorio, así que no hay que copiar nada más.
