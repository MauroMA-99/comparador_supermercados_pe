"""Muestra en la terminal los enlaces de los 10 productos de los cuadros, con el último precio guardado al lado.

    python enlaces.py           los 10 productos
    python enlaces.py leche     solo los que digan "leche"
    python enlaces.py 3         solo el número 3

Sirve para abrir cada página y comprobar el precio. No lee las tiendas ni necesita instalar nada.
"""
import csv
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).parent
TIENDAS = ["Makro", "Plaza Vea", "Metro", "Tottus", "Wong"]


def negrita(texto):
    return f"\033[1m{texto}\033[0m" if sys.stdout.isatty() else texto


def leer(ruta):
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def productos_con_cuadro(raiz=RAIZ):
    """Los productos que tienen cuadro en el README, en el mismo orden."""
    return sorted((p for p in leer(raiz / "config/productos.csv") if p["orden_cuadro"]), key=lambda p: int(p["orden_cuadro"]))


def elegir(productos, pedido):
    """Todos, o solo los que coinciden con un número o una palabra."""
    if not pedido:
        return productos
    if pedido.isdigit():
        return [p for p in productos if p["orden_cuadro"] == pedido]
    return [p for p in productos if pedido.lower() in p["titulo"].lower()]


def texto_precio(oferta, producto):
    """'6 latas: S/ 22.90 (3.82 cada una)'"""
    n, total = int(oferta["cantidad"]), float(oferta["precio_total"])
    nombre = producto["singular"] if n == 1 else producto["plural"]
    cada = "" if n == 1 else f" ({total / n:.2f} c/u)"
    agotado = "" if oferta["disponible"] == "true" else ", agotado"
    pack = "pack de " if oferta["tipo"] == "pack" else "llevando " if n > 1 else ""
    return f"{pack}{n} {nombre}: S/ {total:.2f}{cada}{agotado}"


def lineas(producto, publicaciones, ofertas):
    """Por cada tienda y presentación: el precio guardado y, debajo, el enlace."""
    salida = []
    for tienda in TIENDAS:
        paginas = [p for p in publicaciones if p["producto"] == producto["producto"] and p["tienda"] == tienda]
        salida.append(negrita(tienda) if paginas else f"{tienda}: no lo vende en su web")
        for p in sorted(paginas, key=lambda p: int(p["unidades_por_pack"])):
            suyas = sorted((o for o in ofertas if o["publicacion_id"] == p["publicacion_id"]), key=lambda o: int(o["cantidad"]))
            salida.append("  " + ("; ".join(texto_precio(o, producto) for o in suyas) or "sin precio guardado"))
            salida.append(f"  {p['pagina']}")
    return salida


def main(pedido=""):
    publicaciones = leer(RAIZ / "config/publicaciones.csv")
    ofertas = leer(sorted((RAIZ / "datos/precios").glob("*.csv"))[-1])
    elegidos = elegir(productos_con_cuadro(), pedido)
    if not elegidos:
        sys.exit(f'Ninguno de los 10 productos dice "{pedido}".')
    enlaces = 0
    for p in elegidos:
        print(negrita(f"\n{p['orden_cuadro']}. {p['titulo'].upper()}"))
        texto = lineas(p, publicaciones, ofertas)
        enlaces += sum("https://" in t for t in texto)
        print("\n".join(texto))
    leido = datetime.strptime(max(o["carga_id"] for o in ofertas), "%Y%m%d-%H%M%S")
    print(f"\n{enlaces} enlaces. Precios leídos el {leido:%d/%m/%Y a las %H:%M}; la web puede haber cambiado después.")


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]))
