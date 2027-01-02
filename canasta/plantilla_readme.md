# Comparador de precios de supermercados

**¿Dónde te sale más barato?** El mismo producto, de la misma marca y del mismo tamaño, en cinco supermercados del Perú.

- **Última actualización:** {{actualizado}}.
- **Fuente:** las tiendas en línea de [Makro](https://www.makro.plazavea.com.pe), [Plaza Vea](https://www.plazavea.com.pe), [Metro](https://www.metro.pe), [Tottus](https://www.tottus.com.pe) y [Wong](https://www.wong.pe). Son los precios web en soles, sin descuento de tarjeta.
- **Qué se lee:** {{productos}} productos en {{paginas}} páginas, todos los días cerca de la 1 a. m.
- **Cómo está hecho:** en tres capas, [bronze, silver y gold](CAPAS.md).

**Ir a:** [Qué productos entran](#qué-productos-entran) · [Por tipo de artículo](#por-tipo-de-artículo) · [Producto por producto](#producto-por-producto) · [Según cuántos lleves](#según-cuántos-lleves) · [Cómo funciona](#cómo-funciona)

<sub>Las imágenes tienen los precios del 1 de enero de 2027. Los cuadros se actualizan solos todos los días.</sub>

## Qué productos entran

**Entran marcas populares que venden varios supermercados.** Así se compara lo mismo contra lo mismo.

**No entran las marcas propias de cada supermercado:** Aro en Makro, Bell's en Plaza Vea, Máxima en Metro, Cuisine & Co en Metro y Wong, y Tottus en Tottus. No se venden en la competencia, así que no hay otro precio con el cual compararlas.

## Por tipo de artículo

<img src="docs/imagenes/grupos.webp" width="600" alt="Cada supermercado es el más barato en algo: menestras y enlatados en Makro, lácteos en Plaza Vea, galletas en Tottus, limpieza en Metro y Wong">

Son 5 grupos de 5 productos. El monto es lo que pagas por los cinco juntos. El porcentaje es cuánto más caro sale frente al más barato.

**Por qué esos productos:** de cada tipo entró el más vendido que está en los cinco supermercados. El orden de ventas es el que dan las webs de Makro, Plaza Vea, Metro y Wong. Las excepciones se explican en cada grupo.

**Así va hoy:**

{{resumen_de_grupos}}

<sub>Solo cuentan los supermercados que tienen los cinco productos ese día.</sub>

### Menestras

<img src="docs/imagenes/menestras.webp" width="600" alt="Precio de cinco menestras Costeño en cinco supermercados">

**Qué entró:** arveja partida, lenteja, frijol canario, garbanzo y pallar, todos Costeño de 500 g.

**Por qué:** Costeño es la marca que más veces sale primera en ventas. Tottus solo tiene la arveja y el garbanzo, por eso no lleva total.

### Lácteos

<img src="docs/imagenes/lacteos.webp" width="600" alt="Precio de cinco lácteos en cinco supermercados">

**Qué entró:** queso edam Braedt (440 g), yogurt de fresa Gloria (1.6 kg), mantequilla Gloria (350 g), leche Gloria de lata azul (6 latas de 390 g) y leche condensada Nestlé (393 g).

**Por qué:** es el más vendido de cada tipo. En queso, Braedt y Laive van parejos y entró Braedt. Con Laive, el más barato del grupo sería Makro.

### Enlatados

<img src="docs/imagenes/enlatados.webp" width="600" alt="Precio de cinco enlatados en cinco supermercados">

**Qué entró:** filete de atún Florida y trozos de atún Primor (6 latas de 140 g de cada uno), duraznos Aconcagua (822 g), piña Arica (565 g) y choclo Valle Fértil (432 g).

**Por qué:** el grated de atún no entró porque Tottus y Wong no lo tienen en su web. Los atunes van de a 6 latas porque Makro solo los vende en pack.

### Galletas

<img src="docs/imagenes/galletas.webp" width="600" alt="Precio de cinco galletas en cinco supermercados">

**Qué entró:** soda San Jorge (7 paquetes), salada Ritz (6), vainilla Field (6), chocolate Oreo (12) y naranja Tentación (6).

**Por qué:** es la más vendida de cada sabor.

### Limpieza

<img src="docs/imagenes/limpieza.webp" width="600" alt="Precio de cinco productos de limpieza en cinco supermercados">

**Qué entró:** lejía Clorox (4 kg), detergente en polvo Bolívar (730 g), detergente líquido Ariel (3.7 L), lavavajilla Sapolio (800 g) y suavizante Suavitel (2.3 L).

**Por qué:** la lejía Sapolio de 4.5 kg y el detergente líquido Bolívar de 3 L se venden más, pero Tottus no los tiene. Entraron Clorox y Ariel. El Ariel decide el grupo: sin él, el más barato sería Makro.

## Producto por producto

<img src="docs/imagenes/productos.webp" width="600" alt="La misma avena cuesta 33 % más según dónde la compres: precio de 15 productos en cinco supermercados">

Son 15 productos de despensa y limpieza, una unidad de cada uno. En 9 de ellos, la diferencia entre el más barato y el más caro pasa de 10 %.

## Según cuántos lleves

<img src="docs/imagenes/leche.webp" width="600" alt="La misma leche Gloria, a S/ 3.71 o a S/ 4.50 la lata, según dónde la compres y cuántas lleves">

La misma lata cuesta S/ 4.50 suelta en Metro y Wong, y S/ 3.71 en el pack de 12 de Makro.

Abajo está ese mismo cuadro para **los 10 productos más vendidos** de los {{productos}} del proyecto. Cada casilla es lo mínimo que pagas en esa tienda por esa cantidad, combinando unidades sueltas, packs y precios por cantidad.

🟢 lo más barato de la fila &nbsp;·&nbsp; ↓ cada unidad ya sale a menos por llevar más

**Ir a:** {{indice_de_cuadros}}

<sub>En el celular, desliza cada cuadro hacia un lado para ver las cinco tiendas.</sub>

{{cuadros}}

## Cómo funciona

<img src="docs/imagenes/recorrido.webp" width="600" alt="Recorrido de un precio: GitHub Actions, bronze, silver, gold y el resultado">

Todos los días, cerca de la 1 a. m., GitHub Actions abre la página de cada producto, guarda los precios en [`datos/precios`](datos/precios) y vuelve a escribir este README. Si se atrasa o una tienda no responde, lo intenta otra vez a las 2, 3 y 4 a. m. [Ver las cargas](https://github.com/MauroMA-99/comparador_supermercados_pe/actions/workflows/cargar_precios.yml).

**Para comprobar un precio:** [`python enlaces.py`](enlaces.py) muestra en la terminal los enlaces de esos 10 productos en cada supermercado, sueltos y en pack, con el último precio guardado al lado. Con una palabra, solo los que la tengan: `python enlaces.py leche`.

Qué guarda cada tabla y cómo agregar un producto está en [CAPAS.md](CAPAS.md).

---

Proyecto personal, sin relación con los supermercados ni con las marcas. Las marcas y los logos son de sus dueños.

<sub>Los precios son los publicados en la web de cada tienda. Los dibujos de los productos son propios. Logos: Plaza Vea y Wikimedia Commons.</sub>
