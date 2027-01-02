# Las tres capas y sus tablas

[← Volver a los precios](README.md)

Los precios pasan por tres capas: bronze, silver y gold. Cada una parte de lo que dejó la anterior y lo entrega más listo para usar. A este orden se le llama [arquitectura medallion](https://docs.databricks.com/aws/en/lakehouse/medallion).

<p><img src="docs/capas.svg" width="520" alt="Recorrido de un precio: las cinco tiendas en línea, bronze, silver, gold y el README"></p>

Aquí está cada tabla con todas sus columnas y filas reales de la carga del 1 de enero de 2027, 7:01 p. m. Si un ejemplo es inventado, lo dice.

Cuatro palabras que se repiten:

- **Publicación:** la página de un producto en una tienda. El aceite Primor tiene cinco, una por supermercado.
- **Carga:** una corrida completa del programa. Su nombre es la fecha y la hora en que empezó. `20270101-190126` es la del 1 de enero de 2027 a las 7:01:26 p. m.
- **Clave:** las columnas que, juntas, no se repiten. Con ellas se ubica una sola fila.
- **Vista:** una consulta guardada. Se calcula cada vez que se abre.

## Las nueve tablas

```
capa    tabla               filas  cada fila es
bronze  respuestas             94  una página leída en una carga
silver  publicaciones          94  una página que se vigila
silver  precios               110  un precio de una página en un día
silver  rechazados              0  una página que no pasó la revisión
silver  canasta                 5  un producto de la canasta fija
gold    costo_por_cantidad    250  una cantidad de un producto en una tienda
gold    historial_precios     110  un precio y cuánto cambió
gold    packs                  20  un pack frente a comprar suelto
gold    canasta_diaria          5  la canasta fija en una tienda
```

<sub>En el celular, desliza cada cuadro hacia un lado para verlo completo.</sub>

Las tres últimas son vistas. En SQL, cada nombre lleva adelante su capa: `canasta_bronze.respuestas`, `canasta_silver.precios`, `canasta_gold.packs`.

**Ir a:** [respuestas](#respuestas) · [publicaciones](#publicaciones) · [precios](#precios) · [rechazados](#rechazados) · [canasta](#canasta) · [costo_por_cantidad](#costo_por_cantidad) · [historial_precios](#historial_precios) · [packs](#packs) · [canasta_diaria](#canasta_diaria) · [cómo se unen](#cómo-se-unen)

## 🥉 Bronze: lo que respondió la tienda

Abre cada página y guarda la respuesta completa, sin corregir nada. El precio de ayer ya no está en la web: si aparece un error al leerlo, se vuelve a procesar esta copia.

Código: [`canasta/bronze.py`](canasta/bronze.py)

### `respuestas`

Lo que devolvió cada página. Cada carga agrega 94 filas; las anteriores no se tocan.

**Clave:** `carga_id` + `publicacion_id`

```
columna         qué guarda                                      tipo
carga_id        carga en la que se leyó                         STRING
capturado_en    momento en que se leyó la página, hora de Perú  TIMESTAMP_NTZ
tienda          supermercado                                    STRING
publicacion_id  página leída                                    STRING
url             dirección que abrió el programa                 STRING
estado_http     cómo respondió la tienda: 200 si cargó bien     INT
respuesta       todo lo que devolvió la página, sin tocar       STRING
```

Dos de las 94 filas:

```
carga_id         capturado_en         tienda  publicacion_id   url                                                estado_http  respuesta
20270101-190126  2027-01-01 19:01:28  Makro   makro-aceite-1   https://www.makro.plazavea.com.pe/api/catalog_sy…          200  [{"productId":"100091888","productName":"Aceite Vegetal PRIMOR Clásico Bot…
20270101-190126  2027-01-01 19:03:37  Tottus  tottus-aceite-1  https://www.tottus.com.pe/tottus-pe/articulo/119…          200  <!DOCTYPE html><html lang="es"><head><meta name="viewport"…
```

`estado_http` dice cómo fue la lectura:

- `200` o `206`: la página cargó bien.
- `0`: la tienda no respondió.
- Otro número: el error que dio la tienda. Con `404`, la página ya no existe.

`respuesta` es la columna más pesada:

- Makro, Plaza Vea, Metro y Wong tienen una dirección que entrega solo los datos del producto, en JSON. La del aceite en Makro son 11,008 caracteres.
- En Tottus se lee la página web entera: 1,212,892 caracteres. Los datos del producto vienen adentro, en un bloque JSON.

Las 94 respuestas comprimidas ocupan 3.7 MB.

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

Cada tienda responde a su manera. Aquí las cinco quedan con el mismo formato. `publicaciones` y `canasta` salen de archivos que se llenan a mano; `precios` y `rechazados` se llenan en cada carga.

Código: [`canasta/silver.py`](canasta/silver.py)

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
url                dirección que lee el programa                        STRING
pagina             dirección que abre una persona                       STRING
```

Tres de las 94 filas:

```
publicacion_id       tienda  producto                     unidades_por_pack  contenido  codigo_barras  url                                                pagina
makro-aceite-1       Makro   Aceite Primor Clásico                        1  1.8l       7750243059381  https://www.makro.plazavea.com.pe/api/catalog_sy…  https://www.makro.plazavea.com.pe/aceite-vegetal…
makro-lavavajilla-1  Makro   Lavavajilla Ayudín 3X Poder                  1  900ml      7759918006590  https://www.makro.plazavea.com.pe/api/catalog_sy…  https://www.makro.plazavea.com.pe/lavavajilla-li…
makro-lavavajilla-2  Makro   Lavavajilla Ayudín 3X Poder                  2  900ml      7759918006620  https://www.makro.plazavea.com.pe/api/catalog_sy…  https://www.makro.plazavea.com.pe/lavavajilla-li…
```

El Ayudín tiene dos páginas en Makro: la botella suelta y el pack de 2. Cada una tiene su código de barras y su precio.

`codigo_barras` está vacío en tres páginas, porque la tienda no lo publica. Ahí se revisan solo el peso y las unidades.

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

Cinco de las 110 filas (— es una celda vacía):

```
fecha       tienda  producto                         cantidad  tipo     precio_total  precio_unidad  precio_regular  precio_tarjeta  disponible  publicacion_id       carga_id
2027-01-01  Makro   Aceite Primor Clásico                   1  unidad          17.00        17.0000           17.00               —  true        makro-aceite-1       20270101-190126
2027-01-01  Makro   Aceite Primor Clásico                   3  escalon         48.60        16.2000               —               —  true        makro-aceite-1       20270101-190126
2027-01-01  Makro   Lavavajilla Ayudín 3X Poder             2  pack            28.40        14.2000           28.40               —  true        makro-lavavajilla-2  20270101-190126
2027-01-01  Tottus  Suavizante Downy Intense Floral         2  promo           44.90        22.4500               —               —  true        tottus-suavizante-1  20270101-190126
2027-01-01  Wong    Aceite Primor Clásico                   1  unidad          19.90        19.9000           19.90           18.91  true        wong-aceite-1        20270101-190126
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

**Por qué hay 110 filas si se leen 94 páginas:** cada página da un precio normal (71 `unidad` y 23 `pack`), y 16 dan además un precio por cantidad (15 `escalon` y 1 `promo`). 94 + 16 = 110. Cada día se suman otras tantas.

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
2027-01-01  20270101-190126  makro-aceite-1  Makro   Aceite Primor Clásico  peso distinto: se esperaba 1.8l y dice 'Aceite Vegetal PRIMOR Clásico Botella 900ml'
```

Los motivos:

- `la página no cargó`: la tienda no respondió o dio un error.
- `la tienda no muestra el producto`: lo quitó de su web.
- `peso distinto`, `pack distinto` o `código de barras distinto`: ahora es otro producto.
- `no lo vende la propia tienda`: lo ofrece un vendedor externo.
- `sin stock`: la tienda no da precio.
- `respuesta inesperada`: la tienda cambió el formato de su página.

### `canasta`

Los cinco productos de la canasta fija y cuántas unidades lleva de cada uno. Con ella se compara siempre la misma compra. Sale de la columna `cantidad_canasta` de [`config/productos.csv`](config/productos.csv).

**Clave:** `producto`

```
columna   qué guarda                         tipo
producto  producto                           STRING
cantidad  cuántas unidades lleva la canasta  INT
```

Todas sus filas:

```
producto                                  cantidad
Arroz Extra Costeño                              1
Aceite Primor Clásico                            1
Fideos Don Vittorio spaghetti                    2
Leche evaporada entera Gloria                    6
Filete de atún Florida en aceite vegetal         6
```

## 🥇 Gold: listo para responder

Cada tabla responde una pregunta, sin hacer más cuentas.

Código: [`canasta/gold.py`](canasta/gold.py) para la tabla y [`sql/gold.sql`](sql/gold.sql) para las tres vistas.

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

Cinco de las 250 filas, las de 3 botellas de Ayudín:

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

`costo_total` queda vacío si en esa tienda no se puede llevar esa cantidad. Makro vende la leche solo en pack de 6, así que 1, 2 y 3 latas no tienen costo ahí.

**Por qué son 250 filas:** entre los 15 productos hay 50 cantidades (el aceite tiene tres: 1, 2 y 3 botellas), y cada una se calcula en las 5 tiendas. 50 × 5 = 250.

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

Dos de las 20 filas:

```
fecha       tienda  producto                         unidades  precio_pack  costo_suelto  ahorro  conviene
2027-01-01  Metro   Suavizante Downy Intense Floral         2        44.90         53.80    8.90  true
2027-01-01  Metro   Mayonesa AlaCena                        2        28.00         25.80   -2.20  false
```

- **Downy:** dos botellas sueltas cuestan 2 × 26.90 = 53.80 y el pack 44.90. Ahorras 8.90.
- **Mayonesa:** dos bolsas sueltas cuestan 2 × 12.90 = 25.80 y el pack 28.00. Pagas 2.20 más.

**Por qué son 20 filas si hay 23 packs:** tres no se pueden comparar, porque su tienda no vende la unidad suelta. Son la leche en Makro y en Plaza Vea, y el atún en Makro.

### `canasta_diaria`

**¿Cuánto cuesta la misma compra en cada tienda?** Vista: suma los costos de los cinco productos de `canasta`.

**Clave:** `fecha` + `tienda`

```
columna     qué guarda                                 tipo
fecha       día de los precios                         DATE
tienda      supermercado                               STRING
costo       lo que cuesta la canasta completa          DECIMAL(10,2)
completa    si la tienda tiene los cinco productos     BOOLEAN
cambio_pct  cambio desde su primer día completo, en %  DECIMAL(10,2)
```

Sus cinco filas:

```
fecha       tienda      costo  completa  cambio_pct
2027-01-01  Makro      107.20  true            0.00
2027-01-01  Tottus     107.30  true            0.00
2027-01-01  Plaza Vea  108.80  true            0.00
2027-01-01  Metro      111.30  true            0.00
2027-01-01  Wong            —  false              —
```

- **Makro:** 23.90 (1 arroz) + 17.00 (1 aceite) + 10.40 (2 fideos) + 22.90 (6 leches) + 33.00 (6 atunes) = 107.20.
- **Wong:** la leche no está en su web. La canasta queda incompleta y sin costo, para que no parezca la más barata.

`cambio_pct` compara con el primer día en que esa tienda tuvo los cinco productos. Ese día vale 0.

## Cómo se unen

Estas columnas guardan lo mismo en todas las tablas donde aparecen, y por ellas se unen:

- `publicacion_id`: en `respuestas`, `publicaciones`, `precios`, `rechazados` e `historial_precios`.
- `carga_id`: en `respuestas`, `precios` y `rechazados`.
- `producto`: en todas, menos `respuestas` y `canasta_diaria`.
- `tienda`: en todas, menos `canasta`.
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
- **Una tienda no responde:** tras dos páginas fallidas se la deja tranquila hasta la próxima carga. En el README sale «sin dato hoy» y los días anteriores no se tocan.
- **La página cambió de producto:** no entra al historial. Queda en `rechazados` con el motivo.

## Dónde se guarda cada tabla

Hoy el programa corre en GitHub Actions:

```
tabla               dónde está hoy
respuestas          archivo adjunto a cada carga, por 90 días
publicaciones       config/publicaciones.csv
precios             un archivo por día en datos/precios
rechazados          resumen de cada carga
canasta             config/productos.csv
costo_por_cantidad  se vuelve a calcular en cada carga
las tres vistas     se vuelven a calcular en cada carga
```

Las mismas tablas existen en Databricks, con los mismos nombres. Las llena [`notebooks/cargar_tablas.py`](notebooks/cargar_tablas.py), que usa este mismo código.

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
