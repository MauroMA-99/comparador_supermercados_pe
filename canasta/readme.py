"""Escribe el README.md con un cuadro por producto, a partir de gold."""
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
NB = "\u00a0"  # espacio que no se parte en dos líneas
COMMONS = "https://upload.wikimedia.org/wikipedia/commons"
VEA = "https://plazavea.vteximg.com.br/arquivos"
TOTTUS = "https://media.tottus.com.pe/tottusPE/{}/width=240,height=240,quality=70,format=webp,fit=pad"

TIENDAS = {  # tienda: (logo, ancho en pixeles). Este es el orden de las columnas.
    "Makro": (f"{VEA}/logo-makro-blue-inactive.svg", 84),
    "Plaza Vea": (f"{VEA}/LogoPlazaVeaV2.svg", 84),
    "Metro": (f"{COMMONS}/c/c0/Logo_Metro_Cencosud.png", 54),
    "Tottus": (f"{COMMONS}/d/d4/Logo_Tottus.png", 92),
    "Wong": (f"{COMMONS}/7/76/Logo_Wong_Cencosud.png", 54),
}
PRODUCTOS = {  # producto: título, singular, plural, foto suelta, foto del pack
    "Arroz Extra Costeño": (
        "Arroz Extra Costeño, 5 kg", "bolsa", "bolsas", f"{VEA}/ids/27552451/641425.jpg", None),
    "Aceite Primor Clásico": (
        "Aceite Primor Clásico, 1.8 L", "botella", "botellas", TOTTUS.format("42737351_01"), None),
    "Fideos Don Vittorio spaghetti": (
        "Fideos Don Vittorio spaghetti, 950 g", "bolsa", "bolsas", f"{VEA}/ids/35462678/20277768-1.jpg", None),
    "Leche evaporada entera Gloria": (
        "Leche evaporada entera Gloria, 390 g", "lata", "latas",
        TOTTUS.format("43273633_1"), TOTTUS.format("43273634_1")),
    "Filete de atún Florida en aceite vegetal": (
        "Filete de atún Florida en aceite vegetal, 140 g", "lata", "latas",
        f"{VEA}/ids/34361078/20283923.jpg", f"{VEA}/ids/19913637/20319173.jpg"),
}


def celda(fila, publicada, menor_venta):
    """menor_venta: (cantidad, precio por unidad) de lo mínimo que vende esa tienda ese día."""
    if not publicada:
        return "—<br><sub>no está en su web</sub>"
    if menor_venta is None:
        return f"—<br><sub>sin dato{NB}hoy</sub>"
    if fila["costo_total"] is None:
        return f"—<br><sub>solo pack{NB}de{NB}{menor_venta[0]}</sub>"
    texto = f"{fila['costo_total']:.2f}"
    texto = f"🟢{NB}<b>{texto}</b>" if fila["es_mas_barato"] else texto
    if fila["cantidad"] == 1:
        return texto
    flecha = f"{NB}↓" if fila["costo_unidad"] < menor_venta[1] else ""
    return f"{texto}<br><sub>{fila['costo_unidad']:.2f}{NB}c/u{flecha}</sub>"


def escribir(motor, ruta, productos):
    fecha = motor.consultar("SELECT MAX(fecha) AS fecha FROM canasta_gold.costo_por_cantidad")[0]["fecha"]
    costos = {(f["producto"], f["cantidad"], f["tienda"]): f for f in motor.consultar(
        f"SELECT * FROM canasta_gold.costo_por_cantidad WHERE fecha = DATE '{fecha}'")}
    publicadas = {(f["producto"], f["tienda"]) for f in motor.consultar(
        "SELECT DISTINCT producto, tienda FROM canasta_silver.publicaciones")}
    menores = {}
    for f in motor.consultar(f"""SELECT producto, tienda, cantidad, precio_unidad FROM canasta_silver.precios
                                 WHERE fecha = DATE '{fecha}' AND disponible AND tipo <> 'escalon' ORDER BY cantidad"""):
        menores.setdefault((f["producto"], f["tienda"]), (f["cantidad"], f["precio_unidad"]))

    partes = [
        "# Comparador de precios de supermercados",
        "**¿Dónde te sale más barato?** Cuánto pagas en total por el mismo producto "
        "en cinco supermercados del Perú, según cuántas unidades lleves.",
        f"Precios web en soles del {fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}, sin descuento de tarjeta.",
        "🟢 lo más barato de la fila &nbsp;·&nbsp; ↓ cada unidad ya sale a menos por llevar más",
        "",
        "<sub>En el celular, desliza cada cuadro hacia un lado para ver las cinco tiendas.</sub>",
    ]
    logos = " | ".join(f'<img src="{url}" width="{ancho}" alt="{t}">' for t, (url, ancho) in TIENDAS.items())
    for producto, cantidades in productos.items():
        titulo, singular, plural, foto, foto_pack = PRODUCTOS[producto]
        filas = [f"## {titulo}", "", f"| Llevas | {logos} |", "|:--:|" + ":--:|" * len(TIENDAS)]
        for n in cantidades:
            imagen = foto_pack if foto_pack and n >= 6 else foto
            nombre = singular if n == 1 else plural
            celdas = [celda(costos[(producto, n, t)], (producto, t) in publicadas, menores.get((producto, t)))
                      for t in TIENDAS]
            filas.append(f'| <img src="{imagen}" width="84" alt="{titulo}"><br><b>{n}{NB}{nombre}</b> | '
                         + " | ".join(celdas) + " |")
        partes.append("\n".join(filas))
    partes += ["---", "<sub>Cada casilla es lo mínimo que pagas en esa tienda por esa cantidad exacta, combinando "
               "unidades sueltas, packs y precios por cantidad. Fotos: Plaza Vea y Tottus. "
               "Logos: Plaza Vea y Wikimedia Commons.</sub>"]
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n\n".join(partes) + "\n")
