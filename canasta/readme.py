"""Escribe el README.md con un cuadro por producto, a partir de gold."""
from datetime import datetime

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
NB = "\u00a0"  # espacio que no se parte en dos líneas
COMMONS = "https://upload.wikimedia.org/wikipedia/commons"
VEA = "https://plazavea.vteximg.com.br/arquivos"
TOTTUS = "https://media.tottus.com.pe/tottusPE/{}/width=240,height=240,quality=70,format=webp,fit=pad"

TIENDAS = {  # tienda: (logo, ancho en pixeles, web). Este es el orden de las columnas.
    "Makro": (f"{VEA}/logo-makro-blue-inactive.svg", 84, "https://www.makro.plazavea.com.pe"),
    "Plaza Vea": (f"{VEA}/LogoPlazaVeaV2.svg", 84, "https://www.plazavea.com.pe"),
    "Metro": (f"{COMMONS}/c/c0/Logo_Metro_Cencosud.png", 54, "https://www.metro.pe"),
    "Tottus": (f"{COMMONS}/d/d4/Logo_Tottus.png", 92, "https://www.tottus.com.pe"),
    "Wong": (f"{COMMONS}/7/76/Logo_Wong_Cencosud.png", 54, "https://www.wong.pe"),
}
COMO_SE_ACTUALIZA = (
    "todos los días, cerca de las 7:23 a. m., GitHub Actions abre la página de cada producto, guarda los precios en "
    "[`datos/precios`](datos/precios) y vuelve a escribir este README. "
    "[Ver las cargas](https://github.com/MauroMA-99/comparador_supermercados_pe/actions/workflows/cargar_precios.yml).")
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


def momento(carga_id, fecha):
    """'20270101-184512' -> '1 de enero de 2027, 6:45 p. m. (hora de Perú)'."""
    dia = f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"
    try:
        t = datetime.strptime(carga_id, "%Y%m%d-%H%M%S")
    except ValueError:  # precios anotados a mano: no tienen hora
        return dia
    return f"{dia}, {t.hour % 12 or 12}:{t:%M}{NB}{'a' if t.hour < 12 else 'p'}.{NB}m. (hora de Perú)"


def fuente(paginas):
    """Enlaces a las páginas de un producto. paginas: {tienda: [(unidades, página)]}."""
    partes = []
    for tienda in TIENDAS:
        if paginas.get(tienda):
            (_, primera), *packs = paginas[tienda]
            texto = f"[{tienda}]({primera})"
            if packs:
                texto += " (" + ", ".join(f"[pack{NB}de{NB}{n}]({pagina})" for n, pagina in packs) + ")"
            partes.append(texto)
    return f"<sub>Fuente: {' · '.join(partes)}</sub>"


def escribir(motor, ruta, productos):
    fecha = motor.consultar("SELECT MAX(fecha) AS fecha FROM canasta_gold.costo_por_cantidad")[0]["fecha"]
    costos = {(f["producto"], f["cantidad"], f["tienda"]): f for f in motor.consultar(
        f"SELECT * FROM canasta_gold.costo_por_cantidad WHERE fecha = DATE '{fecha}'")}
    paginas = {producto: {} for producto in productos}
    for f in motor.consultar("SELECT * FROM canasta_silver.publicaciones ORDER BY unidades_por_pack"):
        paginas[f["producto"]].setdefault(f["tienda"], []).append((f["unidades_por_pack"], f["pagina"]))
    ultima = motor.consultar(f"SELECT MAX(carga_id) AS id FROM canasta_silver.precios WHERE fecha = DATE '{fecha}'")[0]["id"]
    menores = {}
    for f in motor.consultar(f"""SELECT producto, tienda, cantidad, precio_unidad FROM canasta_silver.precios
                                 WHERE fecha = DATE '{fecha}' AND disponible AND tipo <> 'escalon' ORDER BY cantidad"""):
        menores.setdefault((f["producto"], f["tienda"]), (f["cantidad"], f["precio_unidad"]))

    webs = [f"[{tienda}]({web})" for tienda, (_, _, web) in TIENDAS.items()]
    partes = [
        "# Comparador de precios de supermercados",
        "**¿Dónde te sale más barato?** Cuánto pagas en total por el mismo producto "
        "en cinco supermercados del Perú, según cuántas unidades lleves.",
        "\n".join([
            f"- **Última actualización:** {momento(ultima, fecha)}.",
            f"- **Fuente:** las tiendas en línea de {', '.join(webs[:-1])} y {webs[-1]}. "
            "Son los precios web en soles, sin descuento de tarjeta.",
            f"- **Cómo se actualiza:** {COMO_SE_ACTUALIZA}",
            "- **Cómo está hecho:** en tres capas, [bronze, silver y gold](CAPAS.md).",
        ]),
        "🟢 lo más barato de la fila &nbsp;·&nbsp; ↓ cada unidad ya sale a menos por llevar más",
        "<sub>En el celular, desliza cada cuadro hacia un lado para ver las cinco tiendas.</sub>",
    ]
    logos = " | ".join(f'<img src="{url}" width="{ancho}" alt="{t}">' for t, (url, ancho, _) in TIENDAS.items())
    for producto, cantidades in productos.items():
        titulo, singular, plural, foto, foto_pack = PRODUCTOS[producto]
        filas = [f"## {titulo}", "", f"| Llevas | {logos} |", "|:--:|" + ":--:|" * len(TIENDAS)]
        for n in cantidades:
            imagen = foto_pack if foto_pack and n >= 6 else foto
            nombre = singular if n == 1 else plural
            celdas = [celda(costos[(producto, n, t)], t in paginas[producto], menores.get((producto, t)))
                      for t in TIENDAS]
            filas.append(f'| <img src="{imagen}" width="84" alt="{titulo}"><br><b>{n}{NB}{nombre}</b> | '
                         + " | ".join(celdas) + " |")
        partes += ["\n".join(filas), fuente(paginas[producto])]
    partes += ["---", "<sub>Cada casilla es lo mínimo que pagas en esa tienda por esa cantidad exacta, combinando "
               "unidades sueltas, packs y precios por cantidad. Fotos: Plaza Vea y Tottus. "
               "Logos: Plaza Vea y Wikimedia Commons.</sub>"]
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n\n".join(partes) + "\n")
