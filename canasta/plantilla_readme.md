# Comparador de precios de supermercados

**¿Dónde te sale más barato?** El mismo producto, de la misma marca y del mismo tamaño, en cinco supermercados del Perú.

- **Última actualización:** {{actualizado}}.
- **Fuente:** las tiendas en línea de [Makro](https://www.makro.plazavea.com.pe), [Plaza Vea](https://www.plazavea.com.pe), [Metro](https://www.metro.pe), [Tottus](https://www.tottus.com.pe) y [Wong](https://www.wong.pe). Son los precios web en soles, sin descuento de tarjeta.
- **Qué se lee:** {{productos}} productos en {{paginas}} páginas, todos los días cerca de la 1 a. m.
- **Cómo está hecho:** en tres capas, [bronze, silver y gold](CAPAS.md).

**Ir a:** [Qué productos entran](#qué-productos-entran) · [Por tipo de artículo](#por-tipo-de-artículo) · [Producto por producto](#producto-por-producto) · [Según cuántos lleves](#según-cuántos-lleves) · [Cómo funciona](#cómo-funciona)

**Todos los cuadros tienen los precios del {{dia}}.** Se vuelven a escribir solos en cada carga.

## Qué productos entran

**Entran marcas populares que venden varios supermercados.** Así se compara lo mismo contra lo mismo.

**No entran las marcas propias de cada supermercado:** Aro en Makro, Bell's en Plaza Vea, Máxima en Metro, Cuisine & Co en Metro y Wong, y Tottus en Tottus. No se venden en la competencia, así que no hay otro precio con el cual compararlas.

## Por tipo de artículo

Son 5 grupos de 5 productos. El monto es lo que pagas por los cinco juntos, con los precios del {{dia}}. El porcentaje es cuánto más caro sale frente al más barato.

{{cuadro_de_grupos}}

🟢 lo más barato de la fila &nbsp;·&nbsp; «tiene 4 de 5»: le falta algún producto, así que no lleva total

**Por qué esos productos:** de cada tipo entró el más vendido que está en los cinco supermercados. El orden de ventas es el que dan las webs de Makro, Plaza Vea, Metro y Wong. Las excepciones se explican en cada grupo.

### Menestras

{{cuadro_menestras}}

**Por qué estos:** Costeño es la marca que más veces sale primera en ventas. Tottus solo tiene la arveja y el garbanzo, por eso no lleva total.

### Lácteos

{{cuadro_lácteos}}

**Por qué estos:** es el más vendido de cada tipo. En queso, Braedt y Laive van parejos y entró Braedt. El 1 de enero, con Laive, el más barato del grupo habría sido Makro.

### Enlatados

{{cuadro_enlatados}}

**Por qué estos:** el grated de atún no entró porque Tottus y Wong no lo tienen en su web. Los atunes van de a 6 latas porque Makro solo los vende en pack.

### Galletas

{{cuadro_galletas}}

**Por qué estos:** es la más vendida de cada sabor.

### Limpieza

{{cuadro_limpieza}}

**Por qué estos:** la lejía Sapolio de 4.5 kg y el detergente líquido Bolívar de 3 L se venden más, pero Tottus no los tiene. Entraron Clorox y Ariel. El Ariel pesa mucho en el total: el 1 de enero, sin él, el más barato habría sido Makro.

## Producto por producto

Son {{lista}} productos de despensa y limpieza, una unidad de cada uno, con los precios del {{dia}}. Van de mayor a menor diferencia entre el más barato y el más caro. En {{pasan_de_10}} de ellos pasa de 10 %.

**La mayor diferencia.** {{mayor_diferencia}}.

{{cuadro_de_la_lista}}

## Según cuántos lleves

La misma lata de leche Gloria cuesta {{leche_una}} si llevas una, y {{leche_varias}}.

Aquí están **los 10 productos más vendidos** de los {{productos}} del proyecto, con los precios del {{dia}}. Cada casilla es lo mínimo que pagas en esa tienda por esa cantidad, combinando unidades sueltas, packs y precios por cantidad.

🟢 lo más barato de la fila &nbsp;·&nbsp; ↓ cada unidad ya sale a menos por llevar más

**Ir a:** {{indice_de_cuadros}}

<sub>En el celular, desliza cada cuadro hacia un lado para ver las cinco tiendas.</sub>

{{cuadros}}

## Cómo funciona

Así viaja un precio, de la web de la tienda al cuadro que lees:

| Paso | Qué hace | Ejemplo: mayonesa AlaCena en Metro |
|:--|:--|:--|
| **GitHub Actions**<br><sub>Python</sub> | Abre las {{paginas}} páginas de producto, sin que nadie lo lance. | |
| **Bronze**<br><sub>crudo</sub> | Guarda la respuesta tal como llega. | `{"Price": 12.9, "ListPrice": 14.0}` |
| **Silver**<br><sub>limpio</sub> | Saca un precio limpio por cada cantidad. | 1 unidad: 12.90<br>pack de 2: 28.00 |
| **Gold**<br><sub>calculado</sub> | Calcula lo mínimo que pagas. | 2 mayonesas: 25.80, sueltas |
| **Resultado**<br><sub>publicado</sub> | El cuadro del día en este README y el historial en Databricks. | |

Todos los días, cerca de la 1 a. m., GitHub Actions abre la página de cada producto, guarda los precios en [`datos/precios`](datos/precios) y vuelve a escribir este README. Si se atrasa o una tienda no responde, lo intenta otra vez a las 2, 3 y 4 a. m. [Ver las cargas](https://github.com/MauroMA-99/comparador_supermercados_pe/actions/workflows/cargar_precios.yml).

**Para comprobar un precio:** [`python enlaces.py`](enlaces.py) muestra en la terminal los enlaces de esos 10 productos en cada supermercado, sueltos y en pack, con el último precio guardado al lado. Con una palabra, solo los que la tengan: `python enlaces.py leche`.

Qué guarda cada tabla y cómo agregar un producto está en [CAPAS.md](CAPAS.md).

---

Proyecto personal, sin relación con los supermercados ni con las marcas. Las marcas y los logos son de sus dueños.

<sub>Los precios son los publicados en la web de cada tienda. Los dibujos de los productos son propios. Logos: Plaza Vea y Wikimedia Commons.</sub>
