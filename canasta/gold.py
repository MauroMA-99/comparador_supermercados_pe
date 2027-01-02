"""Gold: lo mínimo que cuesta llevar cada cantidad en cada tienda."""
from collections import defaultdict
from decimal import Decimal


def costo_minimo(ofertas, n):
    """Lo mínimo que se paga por n unidades exactas (None si no se puede).

    ofertas: lista de (cantidad, precio_total, tipo). Las unidades, los packs y las promos se
    combinan entre sí; el escalon es un precio por unidad que vale desde cierta cantidad.
    """
    fijas = [(c, p) for c, p, tipo in ofertas if tipo != "escalon"]
    if not fijas:
        return None
    mejor = [Decimal(0)] + [None] * n
    for k in range(1, n + 1):
        mejor[k] = min((mejor[k - c] + p for c, p in fijas if c <= k and mejor[k - c] is not None), default=None)
    candidatos = [] if mejor[n] is None else [mejor[n]]
    base = min(c for c, _ in fijas)
    candidatos += [p * n / c for c, p, tipo in ofertas if tipo == "escalon" and n >= c and n % base == 0]
    return min(candidatos).quantize(Decimal("0.01")) if candidatos else None


def cargar(motor, fecha, productos, tiendas):
    """Rehace canasta_gold.costo_por_cantidad para una fecha. productos: {nombre: datos de config/productos.csv}."""
    ofertas = defaultdict(list)
    for r in motor.consultar(f"""SELECT producto, tienda, cantidad, precio_total, tipo FROM canasta_silver.precios
                                 WHERE fecha = DATE '{fecha}' AND disponible"""):
        ofertas[(r["producto"], r["tienda"])].append((r["cantidad"], r["precio_total"], r["tipo"]))
    filas = []
    for producto, datos in productos.items():
        for n in datos["cantidades"]:
            costos = {t: costo_minimo(ofertas[(producto, t)], n) for t in tiendas}
            menor = min((c for c in costos.values() if c is not None), default=None)
            for tienda, costo in costos.items():
                filas.append({"fecha": fecha, "producto": producto, "cantidad": n, "tienda": tienda, "costo_total": costo,
                              "costo_unidad": None if costo is None else (costo / n).quantize(Decimal("0.0001")),
                              "es_mas_barato": costo is not None and costo == menor})
    motor.reemplazar("canasta_gold.costo_por_cantidad", filas, ("fecha",))
    return filas
